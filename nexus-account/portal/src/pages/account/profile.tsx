import { Avatar, Badge, Button, Card, TextField, useToast } from '@nexus/react';
import { useEffect, useRef, useState } from 'react';
import { ensureOk, unwrap } from '../../api.ts';
import { FormError, ResourceView } from '../../components.tsx';
import { useAction, useResource } from '../../hooks.ts';
import { useI18n, type Locale } from '../../i18n.tsx';
import { useSession } from '../../session.tsx';

export function ProfilePage() {
  const { t, setLocale } = useI18n();
  const { api } = useSession();
  const toast = useToast();
  const { resource, reload } = useResource(() => unwrap(api.client.GET('/v1/me')));
  const [form, setForm] = useState({ displayName: '', username: '', locale: 'pl' as Locale });
  const [avatarUrl, setAvatarUrl] = useState<string | undefined>();
  const fileInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (resource.state !== 'ready') return;
    setForm({
      displayName: resource.data.displayName,
      username: resource.data.username ?? '',
      locale: resource.data.locale,
    });
  }, [resource]);

  const hasAvatar = resource.state === 'ready' && resource.data.hasAvatar;
  useEffect(() => {
    if (!hasAvatar) {
      setAvatarUrl(undefined);
      return;
    }
    let url: string | undefined;
    void api.fetch('/v1/me/avatar').then(async (response) => {
      if (!response.ok) return;
      url = URL.createObjectURL(await response.blob());
      setAvatarUrl(url);
    });
    return () => {
      if (url !== undefined) URL.revokeObjectURL(url);
    };
  }, [api, hasAvatar]);

  const save = useAction(async () => {
    const updated = await unwrap(
      api.client.PATCH('/v1/me', {
        body: {
          displayName: form.displayName.trim(),
          locale: form.locale,
          ...(form.username.trim() === '' ? {} : { username: form.username.trim() }),
        },
      }),
    );
    setLocale(updated.locale);
    toast.show(t.common.saved, 'success');
    reload();
  });

  const upload = useAction(async (file: File) => {
    await ensureOk(
      await api.fetch('/v1/me/avatar', {
        method: 'PUT',
        headers: { 'content-type': file.type || 'application/octet-stream' },
        body: file,
      }),
    );
    reload();
  });

  const removeAvatar = useAction(async () => {
    await unwrap(api.client.DELETE('/v1/me/avatar'));
    reload();
  });

  return (
    <>
      <h1 className="text-2xl font-semibold">{t.profile.title}</h1>
      <ResourceView resource={resource} reload={reload}>
        {(profile) => (
          <>
            <Card heading={t.profile.avatar}>
              <div className="flex flex-wrap items-center gap-4">
                <Avatar
                  name={profile.displayName}
                  size="large"
                  {...(avatarUrl === undefined ? {} : { src: avatarUrl })}
                />
                <input
                  ref={fileInput}
                  type="file"
                  accept="image/jpeg,image/png,image/webp,image/avif,image/gif"
                  className="sr-only"
                  aria-label={t.profile.uploadAvatar}
                  onChange={(event) => {
                    const file = event.target.files?.[0];
                    if (file !== undefined) void upload.run(file);
                    event.target.value = '';
                  }}
                />
                <Button onClick={() => fileInput.current?.click()} disabled={upload.pending}>
                  {t.profile.uploadAvatar}
                </Button>
                {profile.hasAvatar ? (
                  <Button variant="ghost" onClick={() => void removeAvatar.run()}>
                    {t.profile.removeAvatar}
                  </Button>
                ) : null}
              </div>
              <p className="nx-text-muted text-sm">{t.profile.avatarHint}</p>
              <FormError code={upload.error ?? removeAvatar.error} />
            </Card>
            <Card>
              <form
                className="flex flex-col gap-4"
                onSubmit={(event) => {
                  event.preventDefault();
                  void save.run();
                }}
              >
                <div className="flex flex-wrap items-center gap-2">
                  <span className="nx-text-muted">{t.profile.email}:</span>
                  <span>{profile.email}</span>
                  {profile.emailVerified ? null : (
                    <Badge tone="warning">{t.profile.emailUnverified}</Badge>
                  )}
                </div>
                <TextField
                  label={t.profile.displayName}
                  value={form.displayName}
                  onChange={(event) => setForm({ ...form, displayName: event.target.value })}
                  required
                />
                <TextField
                  label={t.profile.username}
                  value={form.username}
                  onChange={(event) => setForm({ ...form, username: event.target.value })}
                />
                <label className="flex flex-col gap-1">
                  <span>{t.profile.language}</span>
                  <select
                    className="nx-field__input"
                    value={form.locale}
                    onChange={(event) => setForm({ ...form, locale: event.target.value as Locale })}
                  >
                    <option value="pl">{t.profile.languages.pl}</option>
                    <option value="en">{t.profile.languages.en}</option>
                  </select>
                </label>
                <FormError code={save.error} />
                <div>
                  <Button type="submit" variant="primary" disabled={save.pending}>
                    {t.common.save}
                  </Button>
                </div>
              </form>
            </Card>
          </>
        )}
      </ResourceView>
    </>
  );
}
