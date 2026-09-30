import { Badge, Button, Card } from '@nexus/react';
import { unwrap } from '../../api.ts';
import { FormError, ResourceView, formatBytes, formatDate } from '../../components.tsx';
import { useAction, useResource } from '../../hooks.ts';
import { useI18n } from '../../i18n.tsx';
import { useSession } from '../../session.tsx';

export function SubscriptionPage() {
  const { t, locale } = useI18n();
  const { api } = useSession();
  const { resource, reload } = useResource(() => unwrap(api.client.GET('/v1/me/subscription')));
  const checkout = useAction(async (plan: 'plus' | 'business') => {
    const { url } = await unwrap(
      api.client.POST('/v1/me/subscription/checkout', { body: { plan } }),
    );
    window.location.assign(url);
  });
  const portal = useAction(async () => {
    const { url } = await unwrap(api.client.POST('/v1/me/subscription/portal'));
    window.location.assign(url);
  });
  const number = new Intl.NumberFormat(locale);

  return (
    <>
      <h1 className="text-2xl font-semibold">{t.subscription.title}</h1>
      <ResourceView resource={resource} reload={reload}>
        {(subscription) => (
          <Card heading={t.subscription.currentPlan}>
            <div className="flex flex-wrap items-center gap-3">
              <span className="text-xl font-semibold">
                {t.subscription.plans[subscription.plan]}
              </span>
              <Badge tone={subscription.status === 'active' ? 'success' : 'warning'}>
                {t.subscription.statuses[subscription.status]}
              </Badge>
            </div>
            {subscription.currentPeriodEnd === null ? null : (
              <p className="nx-text-muted">
                {t.subscription.renews} {formatDate(subscription.currentPeriodEnd, locale)}
              </p>
            )}
            <dl className="grid grid-cols-1 gap-x-6 gap-y-2 sm:grid-cols-2">
              <dt className="nx-text-muted">{t.subscription.limits.cloudStorageBytes}</dt>
              <dd className="m-0">{formatBytes(subscription.limits.cloudStorageBytes, locale)}</dd>
              <dt className="nx-text-muted">{t.subscription.limits.assistantMonthlyTokens}</dt>
              <dd className="m-0">{number.format(subscription.limits.assistantMonthlyTokens)}</dd>
              <dt className="nx-text-muted">{t.subscription.limits.devices}</dt>
              <dd className="m-0">{subscription.limits.devices}</dd>
              <dt className="nx-text-muted">{t.subscription.limits.fileVersionsRetentionDays}</dt>
              <dd className="m-0">{subscription.limits.fileVersionsRetentionDays}</dd>
            </dl>
            {subscription.billingEnabled ? (
              <div className="mt-4 flex flex-wrap gap-2">
                {subscription.plan === 'free'
                  ? (['plus', 'business'] as const).map((plan) => (
                      <Button
                        key={plan}
                        variant="primary"
                        onClick={() => void checkout.run(plan)}
                        disabled={checkout.pending}
                      >
                        {t.subscription.upgrade(t.subscription.plans[plan])}
                      </Button>
                    ))
                  : null}
                {subscription.manageable ? (
                  <Button onClick={() => void portal.run()} disabled={portal.pending}>
                    {t.subscription.manage}
                  </Button>
                ) : null}
              </div>
            ) : (
              <p className="nx-text-muted mt-4">{t.subscription.billingDisabled}</p>
            )}
            <FormError code={checkout.error ?? portal.error} />
          </Card>
        )}
      </ResourceView>
    </>
  );
}
