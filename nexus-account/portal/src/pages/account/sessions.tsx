import { Badge, Button, Card, EmptyState, useToast } from '@nexus/react';
import { useState } from 'react';
import { unwrap } from '../../api.ts';
import { FormError, RenameDialog, ResourceView, formatDate } from '../../components.tsx';
import { useAction, useResource } from '../../hooks.ts';
import { useI18n } from '../../i18n.tsx';
import { useSession } from '../../session.tsx';

export function SessionsPage() {
  const { t, locale } = useI18n();
  const { api } = useSession();
  const toast = useToast();
  const sessions = useResource(() => unwrap(api.client.GET('/v1/me/sessions')));
  const devices = useResource(() => unwrap(api.client.GET('/v1/me/devices')));
  const [renaming, setRenaming] = useState<{ id: string; name: string } | undefined>();
  const reloadAll = () => {
    sessions.reload();
    devices.reload();
  };

  const revoke = useAction(async (id: string) => {
    await unwrap(api.client.DELETE('/v1/me/sessions/{id}', { params: { path: { id } } }));
    reloadAll();
  });
  const revokeOthers = useAction(async () => {
    const { revoked } = await unwrap(api.client.POST('/v1/me/sessions/revoke-others'));
    toast.show(t.sessions.revoked(revoked), 'success');
    reloadAll();
  });
  const rename = useAction(async (id: string, name: string) => {
    await unwrap(
      api.client.PATCH('/v1/me/devices/{id}', { params: { path: { id } }, body: { name } }),
    );
    setRenaming(undefined);
    devices.reload();
  });
  const removeDevice = useAction(async (id: string) => {
    await unwrap(api.client.DELETE('/v1/me/devices/{id}', { params: { path: { id } } }));
    reloadAll();
  });

  return (
    <>
      <h1 className="text-2xl font-semibold">{t.nav.sessions}</h1>
      <Card heading={t.sessions.title}>
        <ResourceView resource={sessions.resource} reload={sessions.reload}>
          {({ items }) => (
            <ul className="m-0 list-none p-0">
              {items.map((session) => (
                <li key={session.id} className="list-row">
                  <div className="flex flex-col">
                    <span className="font-semibold">
                      {session.device?.name ?? t.sessions.unknownDevice}{' '}
                      {session.current ? <Badge tone="success">{t.sessions.current}</Badge> : null}
                    </span>
                    <span className="nx-text-muted text-sm">
                      {t.sessions.lastSeen}: {formatDate(session.lastSeenAt, locale)}
                      {session.ip === null ? '' : ` · ${session.ip}`}
                    </span>
                  </div>
                  {session.current ? null : (
                    <Button size="small" onClick={() => void revoke.run(session.id)}>
                      {t.sessions.revoke}
                    </Button>
                  )}
                </li>
              ))}
            </ul>
          )}
        </ResourceView>
        <FormError code={revoke.error ?? revokeOthers.error} />
        <div className="mt-3">
          <Button
            variant="danger"
            onClick={() => void revokeOthers.run()}
            disabled={revokeOthers.pending}
          >
            {t.sessions.revokeOthers}
          </Button>
        </div>
      </Card>
      <Card heading={t.sessions.devices}>
        <ResourceView resource={devices.resource} reload={devices.reload}>
          {({ items }) =>
            items.length === 0 ? (
              <EmptyState heading={t.sessions.empty} />
            ) : (
              <ul className="m-0 list-none p-0">
                {items.map((device) => (
                  <li key={device.id} className="list-row">
                    <div className="flex flex-col">
                      <span className="font-semibold">{device.name}</span>
                      <span className="nx-text-muted text-sm">
                        {device.platform}
                        {device.clientVersion === null ? '' : ` ${device.clientVersion}`} ·{' '}
                        {t.sessions.lastSeen}: {formatDate(device.lastSeenAt, locale)}
                      </span>
                    </div>
                    <div className="flex gap-2">
                      <Button
                        size="small"
                        onClick={() => setRenaming({ id: device.id, name: device.name })}
                      >
                        {t.common.rename}
                      </Button>
                      <Button
                        size="small"
                        variant="danger"
                        onClick={() => void removeDevice.run(device.id)}
                      >
                        {t.common.remove}
                      </Button>
                    </div>
                  </li>
                ))}
              </ul>
            )
          }
        </ResourceView>
        <FormError code={rename.error ?? removeDevice.error} />
      </Card>
      {renaming === undefined ? null : (
        <RenameDialog
          open
          heading={t.common.rename}
          label={t.sessions.devices}
          initial={renaming.name}
          onCancel={() => setRenaming(undefined)}
          onSave={(name) => void rename.run(renaming.id, name)}
        />
      )}
    </>
  );
}
