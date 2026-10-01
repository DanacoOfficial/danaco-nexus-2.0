import { Badge, Button, Card, Dialog, EmptyState, TextField, useToast } from '@nexus/react';
import { startRegistration } from '@simplewebauthn/browser';
import { useState } from 'react';
import { unwrap } from '../../api.ts';
import { FormError, RenameDialog, ResourceView, formatDate } from '../../components.tsx';
import { useAction, useResource } from '../../hooks.ts';
import { useI18n } from '../../i18n.tsx';
import { useSession } from '../../session.tsx';

/** Dialog potwierdzenia hasłem dla operacji obniżających ochronę konta. */
function PasswordConfirm({
  open,
  heading,
  onCancel,
  onConfirm,
  error,
}: {
  open: boolean;
  heading: string;
  onCancel: () => void;
  onConfirm: (password: string) => void;
  error: string | undefined;
}) {
  const { t } = useI18n();
  const [password, setPassword] = useState('');
  return (
    <Dialog
      heading={heading}
      open={open}
      onClose={() => {
        setPassword('');
        onCancel();
      }}
      actions={
        <>
          <Button onClick={onCancel}>{t.common.cancel}</Button>
          <Button variant="danger" onClick={() => onConfirm(password)}>
            {t.common.confirm}
          </Button>
        </>
      }
    >
      <TextField
        label={t.security.confirmPassword}
        type="password"
        autoComplete="current-password"
        value={password}
        onChange={(event) => setPassword(event.target.value)}
      />
      <FormError code={error} />
    </Dialog>
  );
}

function PasswordSection({ hasPassword }: { hasPassword: boolean }) {
  const { t } = useI18n();
  const { api } = useSession();
  const toast = useToast();
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const change = useAction(async () => {
    await unwrap(
      api.client.PUT('/v1/me/password', { body: { currentPassword: current, newPassword: next } }),
    );
    setCurrent('');
    setNext('');
    toast.show(t.security.passwordChanged, 'success');
  });
  if (!hasPassword) {
    return (
      <Card heading={t.security.password}>
        <p className="nx-text-muted">{t.security.noPassword}</p>
      </Card>
    );
  }
  return (
    <Card heading={t.security.password}>
      <form
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          void change.run();
        }}
      >
        <TextField
          label={t.security.currentPassword}
          type="password"
          autoComplete="current-password"
          value={current}
          onChange={(event) => setCurrent(event.target.value)}
          required
        />
        <TextField
          label={t.security.newPassword}
          type="password"
          autoComplete="new-password"
          hint={t.register.passwordHint}
          minLength={12}
          value={next}
          onChange={(event) => setNext(event.target.value)}
          required
        />
        <FormError code={change.error} />
        <div>
          <Button type="submit" variant="primary" disabled={change.pending}>
            {t.security.changePassword}
          </Button>
        </div>
      </form>
    </Card>
  );
}

function RecoveryCodes({ codes }: { codes: readonly string[] }) {
  const { t } = useI18n();
  return (
    <div className="flex flex-col gap-2" aria-live="polite">
      <h3 className="font-semibold">{t.security.recoveryCodes}</h3>
      <p className="nx-text-muted text-sm">{t.security.recoveryDescription}</p>
      <ul className="m-0 grid list-none grid-cols-2 gap-2 p-0">
        {codes.map((code) => (
          <li key={code} className="nx-code">
            {code}
          </li>
        ))}
      </ul>
    </div>
  );
}

function TotpSection({ enabled, onChanged }: { enabled: boolean; onChanged: () => void }) {
  const { t } = useI18n();
  const { api } = useSession();
  const [enrollment, setEnrollment] = useState<
    { secret: string; otpauthUri: string } | undefined
  >();
  const [code, setCode] = useState('');
  const [codes, setCodes] = useState<readonly string[]>([]);
  const [confirming, setConfirming] = useState<'disable' | 'regenerate' | undefined>();

  const start = useAction(async () => setEnrollment(await unwrap(api.client.POST('/v1/me/totp'))));
  const confirm = useAction(async () => {
    const result = await unwrap(
      api.client.POST('/v1/me/totp/confirm', { body: { code: code.trim() } }),
    );
    setCodes(result.recoveryCodes);
    setEnrollment(undefined);
    setCode('');
    onChanged();
  });
  const protectedAction = useAction(async (password: string) => {
    if (confirming === 'disable') {
      await unwrap(api.client.DELETE('/v1/me/totp', { body: { password } }));
      setCodes([]);
      onChanged();
    } else {
      setCodes(
        (await unwrap(api.client.POST('/v1/me/recovery-codes', { body: { password } })))
          .recoveryCodes,
      );
    }
    setConfirming(undefined);
  });

  return (
    <Card heading={t.security.totp}>
      <div className="flex flex-wrap items-center gap-3">
        <Badge tone={enabled ? 'success' : 'warning'}>
          {enabled ? t.security.totpEnabled : t.security.totpDisabled}
        </Badge>
        {enabled ? (
          <>
            <Button onClick={() => setConfirming('regenerate')}>
              {t.security.regenerateCodes}
            </Button>
            <Button variant="danger" onClick={() => setConfirming('disable')}>
              {t.security.disableTotp}
            </Button>
          </>
        ) : enrollment === undefined ? (
          <Button variant="primary" onClick={() => void start.run()} disabled={start.pending}>
            {t.security.enableTotp}
          </Button>
        ) : null}
      </div>
      {enrollment === undefined ? null : (
        <form
          className="mt-4 flex flex-col gap-3"
          onSubmit={(event) => {
            event.preventDefault();
            void confirm.run();
          }}
        >
          <p>{t.security.totpInstructions}</p>
          <a href={enrollment.otpauthUri} className="nx-code">
            {enrollment.otpauthUri}
          </a>
          <p>
            {t.security.totpSecret}: <span className="nx-code">{enrollment.secret}</span>
          </p>
          <TextField
            label={t.security.totpConfirmCode}
            inputMode="numeric"
            autoComplete="one-time-code"
            value={code}
            onChange={(event) => setCode(event.target.value)}
            required
          />
          <FormError code={confirm.error} />
          <div>
            <Button type="submit" variant="primary" disabled={confirm.pending}>
              {t.common.confirm}
            </Button>
          </div>
        </form>
      )}
      <FormError code={start.error} />
      {codes.length > 0 ? <RecoveryCodes codes={codes} /> : null}
      <PasswordConfirm
        open={confirming !== undefined}
        heading={confirming === 'disable' ? t.security.disableTotp : t.security.regenerateCodes}
        onCancel={() => setConfirming(undefined)}
        onConfirm={(password) => void protectedAction.run(password)}
        error={protectedAction.error}
      />
    </Card>
  );
}

function PasskeysSection({ onChanged }: { onChanged: () => void }) {
  const { t, locale } = useI18n();
  const { api } = useSession();
  const { resource, reload } = useResource(() => unwrap(api.client.GET('/v1/me/passkeys')));
  const [removing, setRemoving] = useState<string | undefined>();

  const add = useAction(async () => {
    const options = await unwrap(api.client.POST('/v1/me/passkeys/options'));
    const response = await startRegistration({ optionsJSON: options as never });
    await unwrap(
      api.client.POST('/v1/me/passkeys', {
        body: { name: t.security.passkeyDefaultName, response: response as never },
      }),
    );
    reload();
    onChanged();
  });
  const [renaming, setRenaming] = useState<{ id: string; name: string } | undefined>();
  const rename = useAction(async (id: string, name: string) => {
    await unwrap(
      api.client.PATCH('/v1/me/passkeys/{id}', { params: { path: { id } }, body: { name } }),
    );
    setRenaming(undefined);
    reload();
  });
  const remove = useAction(async (id: string, password: string) => {
    await unwrap(
      api.client.DELETE('/v1/me/passkeys/{id}', { params: { path: { id } }, body: { password } }),
    );
    setRemoving(undefined);
    reload();
    onChanged();
  });

  return (
    <Card heading={t.security.passkeys}>
      <p className="nx-text-muted text-sm">{t.security.passkeysDescription}</p>
      <ResourceView resource={resource} reload={reload}>
        {({ items }) =>
          items.length === 0 ? (
            <EmptyState heading={t.security.noPasskeys} />
          ) : (
            <ul className="m-0 list-none p-0">
              {items.map((item) => (
                <li key={item.id} className="list-row">
                  <div className="flex flex-col">
                    <span className="font-semibold">
                      {item.name} {item.backupState ? <Badge>{t.security.synced}</Badge> : null}
                    </span>
                    <span className="nx-text-muted text-sm">
                      {t.security.lastUsed}:{' '}
                      {item.lastUsedAt === null
                        ? t.common.never
                        : formatDate(item.lastUsedAt, locale)}
                    </span>
                  </div>
                  <div className="flex gap-2">
                    <Button
                      size="small"
                      onClick={() => setRenaming({ id: item.id, name: item.name })}
                    >
                      {t.common.rename}
                    </Button>
                    <Button size="small" variant="danger" onClick={() => setRemoving(item.id)}>
                      {t.common.remove}
                    </Button>
                  </div>
                </li>
              ))}
            </ul>
          )
        }
      </ResourceView>
      <FormError code={add.error ?? rename.error} />
      <div className="mt-3">
        <Button variant="primary" onClick={() => void add.run()} disabled={add.pending}>
          {t.security.addPasskey}
        </Button>
      </div>
      {renaming === undefined ? null : (
        <RenameDialog
          open
          heading={t.common.rename}
          label={t.security.passkeyName}
          initial={renaming.name}
          onCancel={() => setRenaming(undefined)}
          onSave={(name) => void rename.run(renaming.id, name)}
        />
      )}
      {removing === undefined ? null : (
        <PasswordConfirm
          open
          heading={t.common.remove}
          onCancel={() => setRemoving(undefined)}
          onConfirm={(password) => void remove.run(removing, password)}
          error={remove.error}
        />
      )}
    </Card>
  );
}

interface SecurityEvent {
  id: string;
  type: string;
  ip: string | null;
  userAgent: string | null;
  createdAt: string;
}

function EventsSection() {
  const { t, locale } = useI18n();
  const { api } = useSession();
  const [events, setEvents] = useState<SecurityEvent[]>([]);
  const [next, setNext] = useState<string | null>(null);
  const load = async (before?: string) => {
    const page = await unwrap(
      api.client.GET('/v1/me/security-events', {
        params: { query: { limit: 20, ...(before === undefined ? {} : { before }) } },
      }),
    );
    setEvents((current) => (before === undefined ? page.items : [...current, ...page.items]));
    setNext(page.nextBefore);
    return page;
  };
  const { resource, reload } = useResource(() => load());
  const more = useAction((before: string) => load(before));
  return (
    <Card heading={t.security.events}>
      <ResourceView resource={resource} reload={reload}>
        {() => (
          <>
            <ul className="m-0 list-none p-0">
              {events.map((event) => (
                <li key={event.id} className="list-row">
                  <span>{t.security.eventTypes[event.type] ?? event.type}</span>
                  <span className="nx-text-muted text-sm">
                    {formatDate(event.createdAt, locale)}
                    {event.ip === null ? '' : ` · ${event.ip}`}
                  </span>
                </li>
              ))}
            </ul>
            {next === null ? null : (
              <Button onClick={() => void more.run(next)} disabled={more.pending}>
                {t.security.loadMore}
              </Button>
            )}
          </>
        )}
      </ResourceView>
    </Card>
  );
}

export function SecurityPage() {
  const { t } = useI18n();
  const { api } = useSession();
  const { resource, reload } = useResource(() => unwrap(api.client.GET('/v1/me')));
  return (
    <>
      <h1 className="text-2xl font-semibold">{t.security.title}</h1>
      <ResourceView resource={resource} reload={reload}>
        {(profile) => (
          <>
            <PasswordSection hasPassword={profile.hasPassword} />
            <TotpSection enabled={profile.mfa.totp} onChanged={reload} />
            <PasskeysSection onChanged={reload} />
            <EventsSection />
          </>
        )}
      </ResourceView>
    </>
  );
}
