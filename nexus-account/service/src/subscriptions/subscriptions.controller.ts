import { Body, Controller, Get, Headers, HttpCode, Post, Req, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiNoContentResponse, ApiOkResponse, ApiTags } from '@nestjs/swagger';
import type { FastifyRequest } from 'fastify';
import { z } from 'zod';
import { Auth, AuthGuard, RequireScope } from '../tokens/auth.guard.js';
import type { AccessTokenClaims } from '../tokens/token.service.js';
import { BillingService } from './billing.service.js';
import { PLAN_IDS, PLANS } from './plans.js';

const limits = z.object({
  cloudStorageBytes: z.number().int(),
  cloudMaxFileBytes: z.number().int(),
  assistantMonthlyTokens: z.number().int(),
  devices: z.number().int(),
  fileVersionsRetentionDays: z.number().int(),
});
const plansResponse = z.object({
  items: z.array(z.object({ id: z.enum(PLAN_IDS), limits })),
});
const subscriptionResponse = z.object({
  plan: z.enum(PLAN_IDS),
  status: z.enum(['active', 'past_due', 'canceled']),
  currentPeriodEnd: z.iso.datetime().nullable(),
  limits,
  billingEnabled: z.boolean(),
  manageable: z.boolean(),
});
const checkoutRequest = z.object({ plan: z.enum(['plus', 'business']) });
const redirectResponse = z.object({ url: z.url() });

@ApiTags('subscriptions')
@Controller('v1')
export class SubscriptionsController {
  constructor(private readonly billing: BillingService) {}

  @Get('plans')
  @ApiOkResponse({ standardSchema: plansResponse })
  plans(): z.infer<typeof plansResponse> {
    return { items: PLAN_IDS.map((id) => ({ id, limits: PLANS[id] })) };
  }

  @Get('me/subscription')
  @ApiBearerAuth('bearer')
  @UseGuards(AuthGuard)
  @RequireScope('account')
  @ApiOkResponse({ standardSchema: subscriptionResponse })
  subscription(@Auth() auth: AccessTokenClaims): Promise<z.infer<typeof subscriptionResponse>> {
    return this.billing.subscription(auth.userId);
  }

  @Post('me/subscription/checkout')
  @HttpCode(200)
  @ApiBearerAuth('bearer')
  @UseGuards(AuthGuard)
  @RequireScope('account')
  @ApiOkResponse({ standardSchema: redirectResponse })
  async checkout(
    @Auth() auth: AccessTokenClaims,
    @Body({ schema: checkoutRequest }) body: z.infer<typeof checkoutRequest>,
  ): Promise<z.infer<typeof redirectResponse>> {
    return { url: await this.billing.checkout(auth.userId, body.plan) };
  }

  @Post('me/subscription/portal')
  @HttpCode(200)
  @ApiBearerAuth('bearer')
  @UseGuards(AuthGuard)
  @RequireScope('account')
  @ApiOkResponse({ standardSchema: redirectResponse })
  async portal(@Auth() auth: AccessTokenClaims): Promise<z.infer<typeof redirectResponse>> {
    return { url: await this.billing.portal(auth.userId) };
  }

  /** Webhook Stripe: podpis liczony z surowej treści żądania (`rawBody`), nie z przetworzonego JSON. */
  @Post('billing/stripe/webhook')
  @HttpCode(204)
  @ApiNoContentResponse()
  async webhook(
    @Req() request: FastifyRequest & { rawBody?: Buffer },
    @Headers('stripe-signature') signature: string | undefined,
  ): Promise<void> {
    const event = this.billing.verifySignature(request.rawBody?.toString('utf8') ?? '', signature);
    await this.billing.handleEvent(event);
  }
}
