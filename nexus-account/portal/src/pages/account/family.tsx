import { Badge, Button, Card, EmptyState, Switch, TextField, useToast } from '@nexus/react';
import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router';
import { ApiError, unwrap } from '../../api.ts';
import { FormError, ResourceView } from '../../components.tsx';
import { useAction, useResource } from '../../hooks.ts';
import { useI18n } from '../../i18n.tsx';
import { useSession } from '../../session.tsx';

/** Token zaproszenia z linku w wiadomości — czeka w sesji karty na zalogowanie i przyjęcie. */
export const INVITATION_KEY = 'nexus.familyInvitation';

type Mode = 'allowlist' | 'blocklist';

const lines = (text: string) =>
  text
    .split('\n')
    .map((line) => line.trim())
    .filter((line) => line !== '');

function ChildSettings({ childId, editable }: { childId: string; editable: boolean }) {
  const { t } = useI18n();
  const { api } = useSession();
  const toast = useToast();
  const path = { params: { path: { userId: childId } } };
  const settings = useResource(
    () => unwrap(api.client.GET('/v1/families/members/{userId}/settings', path)),
    [childId],
  );
  const [form, setForm] = useState({
    mode: 'blocklist' as Mode,
    allowed: '',
    blocked: '',
    safeSearch: true,
  });
  useEffect(() => {
    if (settings.resource.state === 'ready') {
      const data = settings.resource.data;
      setForm({
        mode: data.mode,
        allowed: data.allowedSites.join('\n'),
        blocked: data.blockedSites.join('\n'),
        safeSearch: data.safeSearch,
      });
    }
  }, [settings.resource]);
  const save = useAction(async () => {
    await unwrap(
      api.client.PUT('/v1/families/members/{userId}/settings', {
        ...path,
        body: {
          mode: form.mode,
          allowedSites: lines(form.allowed),
          blockedSites: lines(form.blocked),
          safeSearch: form.safeSearch,
        },
      }),
    );
    toast.show(t.common.saved, 'success');
    settings.reload();
  });
  return (
    <ResourceView resource={settings.resource} reload={settings.reload}>
      {() => (
        <form
          className="flex flex-col gap-3"
          onSubmit={(event) => {
            event.preventDefault();
            void save.run();
          }}
        >
          <fieldset className="flex flex-col gap-2" disabled={!editable}>
            <legend>{t.family.mode}</legend>
            {(['blocklist', 'allowlist'] as const).map((mode) => (
              <label key={mode} className="flex items-center gap-2">
                <input
                  type="radio"
                  name={`mode-${childId}`}
                  value={mode}
                  checked={form.mode === mode}
                  onChange={() => setForm({ ...form, mode })}
                />
                {t.family.modes[mode]}
              </label>
            ))}
          </fieldset>
          <label className="flex flex-col gap-1">
            <span>{form.mode === 'allowlist' ? t.family.allowedSites : t.family.blockedSites}</span>
            <textarea
              className="nx-field__input"
              rows={5}
              readOnly={!editable}
              placeholder={t.family.sitesHint}
              value={form.mode === 'allowlist' ? form.allowed : form.blocked}
              onChange={(event) =>
                setForm(
                  form.mode === 'allowlist'
                    ? { ...form, allowed: event.target.value }
                    : { ...form, blocked: event.target.value },
                )
              }
            />
          </label>
          <Switch
            label={t.family.safeSearch}
            checked={form.safeSearch}
            disabled={!editable}
            onChange={(safeSearch) => setForm({ ...form, safeSearch })}
          />
          <FormError code={save.error} />
          {editable ? (
            <div>
              <Button type="submit" variant="primary" disabled={save.pending}>
                {t.common.save}
              </Button>
            </div>
          ) : (
            <p className="nx-text-muted">{t.family.childView}</p>
          )}
        </form>
      )}
    </ResourceView>
  );
}

export function FamilyPage() {
  const { t } = useI18n();
  const { api } = useSession();
  const toast = useToast();
  const family = useResource(async () => {
    try {
      return await unwrap(api.client.GET('/v1/families/me'));
    } catch (error) {
      // Brak rodziny to zwykły stan konta, nie błąd wczytywania.
      if (error instanceof ApiError && error.problem.code === 'family_not_found') return null;
      throw error;
    }
  });
  const [invitation, setInvitation] = useState(() => sessionStorage.getItem(INVITATION_KEY));
  const [invite, setInvite] = useState({ email: '', role: 'child' as 'parent' | 'child' });
  const [me, setMe] = useState<string>('');
  useEffect(() => {
    void unwrap(api.client.GET('/v1/me')).then((profile) => setMe(profile.id));
  }, [api]);

  const create = useAction(async () => {
    await unwrap(api.client.POST('/v1/families'));
    family.reload();
  });
  const accept = useAction(async () => {
    await unwrap(
      api.client.POST('/v1/families/invitations/accept', { body: { token: invitation ?? '' } }),
    );
    sessionStorage.removeItem(INVITATION_KEY);
    setInvitation(null);
    family.reload();
  });
  const send = useAction(async () => {
    await unwrap(
      api.client.POST('/v1/families/invitations', {
        body: {
          email: invite.email.trim(),
          role: invite.role,
          locale: document.documentElement.lang === 'en' ? 'en' : 'pl',
        },
      }),
    );
    setInvite({ ...invite, email: '' });
    toast.show(t.family.inviteSent, 'success');
  });
  const remove = useAction(async (userId: string) => {
    await unwrap(
      api.client.DELETE('/v1/families/members/{userId}', { params: { path: { userId } } }),
    );
    family.reload();
  });

  return (
    <>
      <h1 className="text-2xl font-semibold">{t.family.title}</h1>
      <p className="nx-text-muted">{t.family.intro}</p>
      {invitation === null ? null : (
        <Card>
          <p role="status">{t.family.pendingInvitation}</p>
          <FormError code={accept.error} />
          <div>
            <Button variant="primary" onClick={() => void accept.run()} disabled={accept.pending}>
              {t.family.accept}
            </Button>
          </div>
        </Card>
      )}
      <ResourceView resource={family.resource} reload={family.reload}>
        {(data) =>
          data === null ? (
            <Card>
              <EmptyState heading={t.family.none} />
              <FormError code={create.error} />
              <div>
                <Button onClick={() => void create.run()} disabled={create.pending}>
                  {t.family.create}
                </Button>
              </div>
            </Card>
          ) : (
            <>
              <Card heading={t.family.members}>
                <ul className="m-0 list-none p-0">
                  {data.members.map((member) => (
                    <li key={member.userId} className="list-row">
                      <span>
                        {member.displayName}{' '}
                        <span className="nx-text-muted text-sm">{member.email}</span>{' '}
                        <Badge>{t.family.roles[member.role]}</Badge>
                      </span>
                      {data.role === 'parent' && member.userId !== me ? (
                        <Button
                          size="small"
                          variant="ghost"
                          onClick={() => void remove.run(member.userId)}
                        >
                          {t.family.remove}
                        </Button>
                      ) : null}
                    </li>
                  ))}
                </ul>
                <FormError code={remove.error} />
              </Card>
              {data.members
                .filter(
                  (member) =>
                    member.role === 'child' && (data.role === 'parent' || member.userId === me),
                )
                .map((child) => (
                  <Card key={child.userId} heading={`${t.family.settings}: ${child.displayName}`}>
                    <ChildSettings childId={child.userId} editable={data.role === 'parent'} />
                  </Card>
                ))}
              {data.role === 'parent' ? (
                <Card heading={t.family.invite}>
                  <form
                    className="flex flex-col gap-3"
                    onSubmit={(event) => {
                      event.preventDefault();
                      void send.run();
                    }}
                  >
                    <TextField
                      label={t.family.inviteEmail}
                      type="email"
                      value={invite.email}
                      onChange={(event) => setInvite({ ...invite, email: event.target.value })}
                      required
                    />
                    <label className="flex flex-col gap-1">
                      <span>{t.family.inviteRole}</span>
                      <select
                        className="nx-field__input"
                        value={invite.role}
                        onChange={(event) =>
                          setInvite({ ...invite, role: event.target.value as 'parent' | 'child' })
                        }
                      >
                        <option value="child">{t.family.roles.child}</option>
                        <option value="parent">{t.family.roles.parent}</option>
                      </select>
                    </label>
                    <FormError code={send.error} />
                    <div>
                      <Button type="submit" variant="primary" disabled={send.pending}>
                        {t.family.invite}
                      </Button>
                    </div>
                  </form>
                </Card>
              ) : null}
            </>
          )
        }
      </ResourceView>
    </>
  );
}

/** Link z wiadomości (`/family/accept#token=…`): zapamiętuje token i prowadzi do sekcji Rodzina. */
export function FamilyAcceptPage() {
  const navigate = useNavigate();
  const { hash } = useLocation();
  useEffect(() => {
    const token = new URLSearchParams(hash.slice(1)).get('token');
    if (token !== null) sessionStorage.setItem(INVITATION_KEY, token);
    void navigate('/family', { replace: true });
  }, [hash, navigate]);
  return null;
}
