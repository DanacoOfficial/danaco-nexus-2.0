import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { createServer, type Server } from 'node:http';
import type { AddressInfo } from 'node:net';
import { createHmac, randomBytes } from 'node:crypto';
import { startTestApp, type TestApp } from './app.js';
import { client, login, registerVerified, uniqueEmail } from './helpers.js';
import { BillingService } from '../src/subscriptions/billing.service.js';

const WEBHOOK_SECRET = 'whsec_test_secret';

/** Atrapa API Stripe: zapisuje żądania i zwraca adresy sesji Checkout / Portalu. */
class FakeStripe {
  private server!: Server;
  url = '';
  requests: { path: string; form: URLSearchParams; authorization: string | undefined }[] = [];
  fail = false;

  async start() {
    this.server = createServer((request, response) => {
      let body = '';
      request.on('data', (chunk: Buffer) => (body += chunk.toString()));
      request.on('end', () => {
        this.requests.push({
          path: request.url ?? '',
          form: new URLSearchParams(body),
          authorization: request.headers.authorization,
        });
        response.writeHead(this.fail ? 500 : 200, { 'content-type': 'application/json' });
        response.end(JSON.stringify({ url: `https://checkout.stripe.test${request.url ?? ''}` }));
      });
    });
    await new Promise<void>((resolve) => this.server.listen(0, '127.0.0.1', resolve));
    this.url = `http://127.0.0.1:${(this.server.address() as AddressInfo).port}`;
  }

  stop() {
    return new Promise<void>((resolve) => this.server.close(() => resolve()));
  }
}

const stripe = new FakeStripe();
let testApp: TestApp;
let billingApp: TestApp;

beforeAll(async () => {
  await stripe.start();
  testApp = await startTestApp();
  billingApp = await startTestApp({
    STRIPE_SECRET_KEY: 'sk_test_nexus',
    STRIPE_WEBHOOK_SECRET: WEBHOOK_SECRET,
    STRIPE_PRICE_PLUS: 'price_plus',
    STRIPE_PRICE_BUSINESS: 'price_business',
    STRIPE_API_URL: stripe.url,
  });
});
afterAll(async () => {
  await testApp.close();
  await billingApp.close();
  await stripe.stop();
});

function signedWebhook(
  app: TestApp,
  event: unknown,
  options: { secret?: string; age?: number } = {},
) {
  const payload = JSON.stringify(event);
  const timestamp = Math.floor(Date.now() / 1000) - (options.age ?? 0);
  const signature = createHmac('sha256', options.secret ?? WEBHOOK_SECRET)
    .update(`${timestamp}.${payload}`)
    .digest('hex');
  return app.app.inject({
    method: 'POST',
    url: '/v1/billing/stripe/webhook',
    headers: {
      'content-type': 'application/json',
      'stripe-signature': `t=${timestamp},v1=deadbeef,v1=${signature}`,
    },
    payload,
  });
}

const eventId = () => `evt_${randomBytes(8).toString('hex')}`;

describe('plany i subskrypcje', () => {
  it('publikuje plany z limitami, a bez klucza płatności wyłącza zakup', async () => {
    const http = client(testApp.app);
    const plans = await http.request('GET', '/v1/plans');
    expect(plans.json<{ items: { id: string }[] }>().items.map((plan) => plan.id)).toEqual([
      'free',
      'plus',
      'business',
    ]);
    const tokens = await login(http, await registerVerified(http));
    const subscription = await http.request('GET', '/v1/me/subscription', {
      token: tokens.accessToken,
    });
    expect(subscription.json()).toMatchObject({
      plan: 'free',
      status: 'active',
      billingEnabled: false,
      manageable: false,
      limits: { devices: 5 },
    });
    const checkout = await http.request('POST', '/v1/me/subscription/checkout', {
      token: tokens.accessToken,
      body: { plan: 'plus' },
    });
    expect(checkout.json()).toMatchObject({ status: 503, code: 'billing_disabled' });
    const webhook = await signedWebhook(testApp, {
      id: eventId(),
      type: 'x',
      data: { object: {} },
    });
    expect(webhook.statusCode).toBe(503);
  });

  it('zakup, zmiana i anulowanie planu przez Checkout i webhooki Stripe', async () => {
    const http = client(billingApp.app);
    const email = await registerVerified(http, uniqueEmail('billing'));
    const tokens = await login(http, email);
    const me = await http.request('GET', '/v1/me', { token: tokens.accessToken });
    const userId = me.json<{ id: string }>().id;

    const noPortal = await http.request('POST', '/v1/me/subscription/portal', {
      token: tokens.accessToken,
    });
    expect(noPortal.json()).toMatchObject({ status: 409, code: 'no_paid_subscription' });

    const checkout = await http.request('POST', '/v1/me/subscription/checkout', {
      token: tokens.accessToken,
      body: { plan: 'plus' },
    });
    expect(checkout.json()).toEqual({ url: 'https://checkout.stripe.test/v1/checkout/sessions' });
    const sent = stripe.requests.at(-1);
    expect(sent?.authorization).toBe('Bearer sk_test_nexus');
    expect(sent?.form.get('line_items[0][price]')).toBe('price_plus');
    expect(sent?.form.get('client_reference_id')).toBe(userId);
    expect(sent?.form.get('customer_email')).toBe(email);

    const customer = `cus_${randomBytes(6).toString('hex')}`;
    const completed = {
      id: eventId(),
      type: 'checkout.session.completed',
      data: {
        object: { id: 'cs_1', customer, subscription: 'sub_1', client_reference_id: userId },
      },
    };
    expect((await signedWebhook(billingApp, completed)).statusCode).toBe(204);
    const periodEnd = Math.floor(Date.now() / 1000) + 30 * 24 * 3600;
    const updated = (price: string, status: string) => ({
      id: eventId(),
      type: 'customer.subscription.updated',
      data: {
        object: {
          id: 'sub_1',
          customer,
          status,
          items: { data: [{ price: { id: price }, current_period_end: periodEnd }] },
        },
      },
    });
    const upgrade = updated('price_business', 'active');
    expect((await signedWebhook(billingApp, upgrade)).statusCode).toBe(204);
    // Powtórzone zdarzenie (retry Stripe) nie zmienia stanu drugi raz.
    expect((await signedWebhook(billingApp, upgrade)).statusCode).toBe(204);
    let subscription = await http.request('GET', '/v1/me/subscription', {
      token: tokens.accessToken,
    });
    expect(subscription.json()).toMatchObject({
      plan: 'business',
      status: 'active',
      manageable: true,
      currentPeriodEnd: new Date(periodEnd * 1000).toISOString(),
    });

    const portal = await http.request('POST', '/v1/me/subscription/portal', {
      token: tokens.accessToken,
    });
    expect(portal.json()).toEqual({
      url: 'https://checkout.stripe.test/v1/billing_portal/sessions',
    });
    await http.request('POST', '/v1/me/subscription/checkout', {
      token: tokens.accessToken,
      body: { plan: 'business' },
    });
    expect(stripe.requests.at(-1)?.form.get('customer')).toBe(customer);

    await signedWebhook(billingApp, updated('price_business', 'past_due'));
    subscription = await http.request('GET', '/v1/me/subscription', { token: tokens.accessToken });
    expect(subscription.json()).toMatchObject({ plan: 'business', status: 'past_due' });
    await signedWebhook(billingApp, updated('price_unknown', 'active'));
    subscription = await http.request('GET', '/v1/me/subscription', { token: tokens.accessToken });
    expect(subscription.json()).toMatchObject({ plan: 'free' });

    await signedWebhook(billingApp, {
      id: eventId(),
      type: 'customer.subscription.deleted',
      data: { object: { id: 'sub_1', customer, status: 'canceled' } },
    });
    subscription = await http.request('GET', '/v1/me/subscription', { token: tokens.accessToken });
    expect(subscription.json()).toMatchObject({
      plan: 'free',
      status: 'canceled',
      currentPeriodEnd: null,
    });
    const events = await http.request('GET', '/v1/me/security-events', {
      token: tokens.accessToken,
    });
    expect(events.json<{ items: { type: string }[] }>().items.map((item) => item.type)).toContain(
      'subscription.changed',
    );

    // Zdarzenia bez znaczenia dla subskrypcji i dla nieznanego klienta są przyjmowane bez zmian.
    expect(
      (
        await signedWebhook(billingApp, {
          id: eventId(),
          type: 'invoice.paid',
          data: { object: { id: 'in_1' } },
        })
      ).statusCode,
    ).toBe(204);
    expect(
      (
        await signedWebhook(billingApp, {
          id: eventId(),
          type: 'customer.subscription.updated',
          data: { object: { id: 'sub_x', status: 'active' } },
        })
      ).statusCode,
    ).toBe(204);

    stripe.fail = true;
    const providerDown = await http.request('POST', '/v1/me/subscription/checkout', {
      token: tokens.accessToken,
      body: { plan: 'plus' },
    });
    stripe.fail = false;
    expect(providerDown.json()).toMatchObject({ status: 502, code: 'billing_provider_error' });
  });

  it('odrzuca webhook z błędnym podpisem, starym znacznikiem czasu lub bez nagłówka', async () => {
    const event = { id: eventId(), type: 'invoice.paid', data: { object: { id: 'in_1' } } };
    expect((await signedWebhook(billingApp, event, { secret: 'whsec_obcy' })).json()).toMatchObject(
      {
        status: 400,
        code: 'invalid_signature',
      },
    );
    expect((await signedWebhook(billingApp, event, { age: 600 })).json()).toMatchObject({
      code: 'invalid_signature',
    });
    const noHeader = await billingApp.app.inject({
      method: 'POST',
      url: '/v1/billing/stripe/webhook',
      headers: { 'content-type': 'application/json' },
      payload: JSON.stringify(event),
    });
    expect(noHeader.json()).toMatchObject({ code: 'invalid_signature' });
    await expect(
      billingApp.app.get(BillingService).checkout(crypto.randomUUID(), 'plus'),
    ).rejects.toMatchObject({
      code: 'user_not_found',
    });
  });

  it('nie zapisuje niepoprawnego adresu IP z X-Forwarded-For', async () => {
    const http = client(testApp.app, '10.0.0.256');
    const registered = await http.request('POST', '/v1/auth/register', {
      body: { email: uniqueEmail(), password: 'Poprawne-Haslo-2026!', displayName: 'IP' },
    });
    expect(registered.statusCode).toBe(202);
  });
});
