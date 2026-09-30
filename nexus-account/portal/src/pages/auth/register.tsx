import { Button, EmptyState, TextField } from '@nexus/react';
import { useState } from 'react';
import { Link } from 'react-router';
import { unwrap } from '../../api.ts';
import { AuthLayout, FormError } from '../../components.tsx';
import { useAction } from '../../hooks.ts';
import { useI18n } from '../../i18n.tsx';
import { useSession } from '../../session.tsx';

export function RegisterPage() {
  const { t, locale } = useI18n();
  const { api } = useSession();
  const [form, setForm] = useState({ email: '', displayName: '', username: '', password: '' });
  const [done, setDone] = useState(false);
  const register = useAction(async () => {
    await unwrap(
      api.client.POST('/v1/auth/register', {
        body: {
          email: form.email.trim(),
          displayName: form.displayName.trim(),
          password: form.password,
          locale,
          ...(form.username.trim() === '' ? {} : { username: form.username.trim() }),
        },
      }),
    );
    setDone(true);
  });
  const field = (name: keyof typeof form) => ({
    value: form[name],
    onChange: (event: { target: { value: string } }) =>
      setForm((current) => ({ ...current, [name]: event.target.value })),
  });

  if (done) {
    return (
      <AuthLayout title={t.register.title}>
        <EmptyState
          heading={t.register.doneTitle}
          description={t.register.doneDescription}
          actions={<Link to="/login">{t.login.title}</Link>}
        />
      </AuthLayout>
    );
  }

  return (
    <AuthLayout title={t.register.title}>
      <form
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          void register.run();
        }}
      >
        <TextField
          label={t.register.email}
          type="email"
          autoComplete="email"
          required
          {...field('email')}
        />
        <TextField
          label={t.register.displayName}
          autoComplete="name"
          required
          {...field('displayName')}
        />
        <TextField label={t.register.username} autoComplete="username" {...field('username')} />
        <TextField
          label={t.register.password}
          type="password"
          autoComplete="new-password"
          minLength={12}
          hint={t.register.passwordHint}
          required
          {...field('password')}
        />
        <FormError code={register.error} />
        <Button type="submit" variant="primary" disabled={register.pending}>
          {t.register.submit}
        </Button>
        <Link to="/login" className="text-sm">
          {t.register.haveAccount}
        </Link>
      </form>
    </AuthLayout>
  );
}
