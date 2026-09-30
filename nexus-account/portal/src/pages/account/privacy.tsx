import { Button, Card, Dialog, EmptyState, TextField } from '@nexus/react';
import { useState } from 'react';
import { useNavigate } from 'react-router';
import { ensureOk, unwrap } from '../../api.ts';
import { FormError, ResourceView, formatDate } from '../../components.tsx';
import { useAction, useResource } from '../../hooks.ts';
import { useI18n } from '../../i18n.tsx';
import { useSession } from '../../session.tsx';

export function PrivacyPage() {
  const { t, locale } = useI18n();
  const { api, endSession } = useSession();
  const navigate = useNavigate();
  const profile = useResource(() => unwrap(api.client.GET('/v1/me')));
  const exports = useResource(() => unwrap(api.client.GET('/v1/me/exports')));
  const [confirming, setConfirming] = useState(false);
  const [password, setPassword] = useState('');

  const requestExport = useAction(async () => {
    await unwrap(api.client.POST('/v1/me/exports'));
    exports.reload();
  });
  const download = useAction(async (id: string) => {
    const response = await ensureOk(await api.fetch(`/v1/me/exports/${id}`));
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement('a');
    link.href = url;
    link.download = `nexus-account-${id}.json.gz`;
    link.click();
    URL.revokeObjectURL(url);
  });
  const deleteAccount = useAction(async () => {
    await unwrap(api.client.DELETE('/v1/me', { body: password === '' ? {} : { password } }));
    // Usługa kończy wszystkie sesje — łącznie z bieżącą; anulować można po ponownym logowaniu.
    setConfirming(false);
    endSession();
    void navigate('/login', { replace: true });
  });
  const cancelDeletion = useAction(async () => {
    await unwrap(api.client.POST('/v1/me/deletion/cancel'));
    profile.reload();
  });

  return (
    <>
      <h1 className="text-2xl font-semibold">{t.privacy.title}</h1>
      <Card heading={t.privacy.exportTitle}>
        <p className="nx-text-muted">{t.privacy.exportDescription}</p>
        <ResourceView resource={exports.resource} reload={exports.reload}>
          {({ items }) =>
            items.length === 0 ? (
              <EmptyState heading={t.privacy.noExports} />
            ) : (
              <ul className="m-0 list-none p-0">
                {items.map((item) => (
                  <li key={item.id} className="list-row">
                    <span>
                      {formatDate(item.createdAt, locale)}{' '}
                      <span className="nx-text-muted text-sm">
                        · {t.privacy.expires} {formatDate(item.expiresAt, locale)}
                      </span>
                    </span>
                    <Button size="small" onClick={() => void download.run(item.id)}>
                      {t.privacy.download}
                    </Button>
                  </li>
                ))}
              </ul>
            )
          }
        </ResourceView>
        <FormError code={requestExport.error ?? download.error} />
        <div className="mt-3">
          <Button
            variant="primary"
            onClick={() => void requestExport.run()}
            disabled={requestExport.pending}
          >
            {t.privacy.requestExport}
          </Button>
        </div>
      </Card>
      <ResourceView resource={profile.resource} reload={profile.reload}>
        {(me) => (
          <Card heading={t.privacy.deleteTitle}>
            {me.deletionScheduledAt === null ? (
              <>
                <p className="nx-text-muted">{t.privacy.deleteDescription}</p>
                <div>
                  <Button variant="danger" onClick={() => setConfirming(true)}>
                    {t.privacy.deleteAccount}
                  </Button>
                </div>
              </>
            ) : (
              <>
                <p role="status">
                  {t.privacy.deleteScheduled(formatDate(me.deletionScheduledAt, locale))}
                </p>
                <div>
                  <Button
                    onClick={() => void cancelDeletion.run()}
                    disabled={cancelDeletion.pending}
                  >
                    {t.privacy.cancelDeletion}
                  </Button>
                </div>
              </>
            )}
            <FormError code={cancelDeletion.error} />
            <Dialog
              heading={t.privacy.deleteConfirm}
              open={confirming}
              onClose={() => setConfirming(false)}
              actions={
                <>
                  <Button onClick={() => setConfirming(false)}>{t.common.cancel}</Button>
                  <Button
                    variant="danger"
                    onClick={() => void deleteAccount.run()}
                    disabled={deleteAccount.pending}
                  >
                    {t.privacy.deleteAccount}
                  </Button>
                </>
              }
            >
              <p>{t.privacy.deleteDescription}</p>
              {me.hasPassword ? (
                <TextField
                  label={t.security.confirmPassword}
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                />
              ) : null}
              <FormError code={deleteAccount.error} />
            </Dialog>
          </Card>
        )}
      </ResourceView>
    </>
  );
}
