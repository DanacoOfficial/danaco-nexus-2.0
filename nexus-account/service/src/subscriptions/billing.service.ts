import { Inject, Injectable } from '@nestjs/common';
import { eq } from 'drizzle-orm';
import type { Redis } from 'ioredis';
import { createHmac } from 'node:crypto';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DATABASE, type Database } from '../database/database.module.js';
import { subscriptions, users } from '../database/schema.js';
import { REDIS } from '../redis/redis.module.js';
import { safeEqual } from '../common/crypto.js';
import { DomainError } from '../common/problem.js';
import { AuditService } from '../audit/audit.service.js';
import { PLANS, type PlanId } from './plans.js';

const WEBHOOK_TOLERANCE_SECONDS = 300;
const EVENT_TTL_SECONDS = 7 * 24 * 3600;

const billingDisabled = () =>
  new DomainError('billing_disabled', 503, 'Service Unavailable', 'Płatności są niedostępne');
const invalidSignature = () =>
  new DomainError('invalid_signature', 400, 'Bad Request', 'Nieprawidłowy podpis webhooka');

interface StripeObject {
  id: string;
  customer?: string;
  subscription?: string;
  client_reference_id?: string;
  status?: string;
  current_period_end?: number;
  items?: { data: { price: { id: string }; current_period_end?: number }[] };
}

interface StripeEvent {
  id: string;
  type: string;
  data: { object: StripeObject };
}

/**
 * Subskrypcje płatne przez Stripe: Checkout (zakup), Customer Portal (zmiana i anulowanie),
 * webhook z weryfikacją podpisu HMAC-SHA256 i tolerancją czasu (ochrona przed powtórzeniem)
 * oraz idempotencją po identyfikatorze zdarzenia. Stan planu w bazie zmienia wyłącznie webhook.
 */
@Injectable()
export class BillingService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    @Inject(REDIS) private readonly redis: Redis,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
    private readonly audit: AuditService,
  ) {}

  get enabled(): boolean {
    return (
      this.config.STRIPE_SECRET_KEY !== undefined && this.config.STRIPE_WEBHOOK_SECRET !== undefined
    );
  }

  private credentials(): { secretKey: string; webhookSecret: string } {
    const secretKey = this.config.STRIPE_SECRET_KEY;
    const webhookSecret = this.config.STRIPE_WEBHOOK_SECRET;
    if (secretKey === undefined || webhookSecret === undefined) throw billingDisabled();
    return { secretKey, webhookSecret };
  }

  private priceFor(plan: Exclude<PlanId, 'free'>): string {
    const price =
      plan === 'plus' ? this.config.STRIPE_PRICE_PLUS : this.config.STRIPE_PRICE_BUSINESS;
    if (price === undefined) throw billingDisabled();
    return price;
  }

  private planForPrice(price: string | undefined): PlanId | undefined {
    if (price === undefined) return undefined;
    if (price === this.config.STRIPE_PRICE_PLUS) return 'plus';
    if (price === this.config.STRIPE_PRICE_BUSINESS) return 'business';
    return undefined;
  }

  private async stripe(path: string, parameters: Record<string, string>): Promise<{ url: string }> {
    const { secretKey } = this.credentials();
    const response = await fetch(new URL(path, this.config.STRIPE_API_URL), {
      method: 'POST',
      headers: {
        authorization: `Bearer ${secretKey}`,
        'content-type': 'application/x-www-form-urlencoded',
      },
      body: new URLSearchParams(parameters),
      signal: AbortSignal.timeout(10_000),
    });
    if (!response.ok) {
      throw new DomainError(
        'billing_provider_error',
        502,
        'Bad Gateway',
        'Dostawca płatności nie odpowiada',
      );
    }
    return (await response.json()) as { url: string };
  }

  async subscription(userId: string) {
    const [row] = await this.db
      .select()
      .from(subscriptions)
      .where(eq(subscriptions.userId, userId));
    if (row === undefined) {
      throw new DomainError('user_not_found', 404, 'Not Found', 'Konto nie istnieje');
    }
    return {
      plan: row.plan,
      status: row.status,
      currentPeriodEnd: row.currentPeriodEnd?.toISOString() ?? null,
      limits: PLANS[row.plan],
      billingEnabled: this.enabled,
      manageable: row.providerCustomerId !== null,
    };
  }

  async checkout(userId: string, plan: Exclude<PlanId, 'free'>): Promise<string> {
    const [row] = await this.db
      .select({ email: users.email, customer: subscriptions.providerCustomerId })
      .from(users)
      .leftJoin(subscriptions, eq(subscriptions.userId, users.id))
      .where(eq(users.id, userId));
    if (row === undefined)
      throw new DomainError('user_not_found', 404, 'Not Found', 'Konto nie istnieje');
    const session = await this.stripe('/v1/checkout/sessions', {
      mode: 'subscription',
      'line_items[0][price]': this.priceFor(plan),
      'line_items[0][quantity]': '1',
      client_reference_id: userId,
      success_url: new URL('/subscription?checkout=success', this.config.PORTAL_ORIGIN).href,
      cancel_url: new URL('/subscription?checkout=canceled', this.config.PORTAL_ORIGIN).href,
      ...(row.customer == null ? { customer_email: row.email } : { customer: row.customer }),
    });
    return session.url;
  }

  async portal(userId: string): Promise<string> {
    const [row] = await this.db
      .select({ customer: subscriptions.providerCustomerId })
      .from(subscriptions)
      .where(eq(subscriptions.userId, userId));
    if (row?.customer == null) {
      throw new DomainError(
        'no_paid_subscription',
        409,
        'Conflict',
        'Konto nie ma płatnej subskrypcji',
      );
    }
    const session = await this.stripe('/v1/billing_portal/sessions', {
      customer: row.customer,
      return_url: new URL('/subscription', this.config.PORTAL_ORIGIN).href,
    });
    return session.url;
  }

  /** Nagłówek `Stripe-Signature: t=<czas>,v1=<hmac>[,v1=…]`; podpis liczony z `<czas>.<treść>`. */
  verifySignature(payload: string, header: string | undefined, now = Date.now()): StripeEvent {
    const { webhookSecret } = this.credentials();
    const parts = (header ?? '').split(',').map((part) => part.split('=', 2) as [string, string]);
    const timestamp = Number(parts.find(([key]) => key === 't')?.[1]);
    const signatures = parts.filter(([key]) => key === 'v1').map(([, value]) => value);
    if (
      !Number.isFinite(timestamp) ||
      Math.abs(now / 1000 - timestamp) > WEBHOOK_TOLERANCE_SECONDS
    ) {
      throw invalidSignature();
    }
    const expected = createHmac('sha256', webhookSecret)
      .update(`${timestamp}.${payload}`)
      .digest('hex');
    if (!signatures.some((signature) => safeEqual(signature, expected))) throw invalidSignature();
    return JSON.parse(payload) as StripeEvent;
  }

  async handleEvent(event: StripeEvent): Promise<void> {
    const fresh = await this.redis.set(
      `stripe-event:${event.id}`,
      '1',
      'EX',
      EVENT_TTL_SECONDS,
      'NX',
    );
    if (fresh === null) return;
    const object = event.data.object;
    if (event.type === 'checkout.session.completed' && object.client_reference_id !== undefined) {
      await this.db
        .update(subscriptions)
        .set({
          providerCustomerId: object.customer ?? null,
          providerSubscriptionId: object.subscription ?? null,
          updatedAt: new Date(),
        })
        .where(eq(subscriptions.userId, object.client_reference_id));
      return;
    }
    if (
      event.type === 'customer.subscription.updated' ||
      event.type === 'customer.subscription.deleted'
    ) {
      const item = object.items?.data[0];
      const plan = this.planForPrice(item?.price.id);
      const active =
        event.type === 'customer.subscription.updated' &&
        ['active', 'trialing', 'past_due'].includes(object.status ?? '');
      const periodEnd = item?.current_period_end ?? object.current_period_end;
      const [updated] = await this.db
        .update(subscriptions)
        .set({
          plan: active && plan !== undefined ? plan : 'free',
          status: object.status === 'past_due' ? 'past_due' : active ? 'active' : 'canceled',
          currentPeriodEnd: periodEnd === undefined ? null : new Date(periodEnd * 1000),
          providerSubscriptionId: object.id,
          updatedAt: new Date(),
        })
        .where(eq(subscriptions.providerCustomerId, object.customer ?? ''))
        .returning({ userId: subscriptions.userId, plan: subscriptions.plan });
      if (updated !== undefined) {
        await this.audit.record(
          'subscription.changed',
          updated.userId,
          { ip: undefined, userAgent: undefined },
          {
            plan: updated.plan,
            event: event.type,
          },
        );
      }
    }
  }
}
