import { Button, EmptyState, Spinner, TextField } from '@nexus/react';
import { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { unwrap } from '../../api.ts';
import { AuthLayout, FormError } from '../../components.tsx';
import { useAction } from '../../hooks.ts';
import { errorMessage, useI18n } from '../../i18n.tsx';
import { useSession } from '../../session.tsx';
import { browserDevice } from '../../device.ts';
import { useCompleteLogin } from './login.tsx';

/** Tokeny jednorazowe przychodzą we fragmencie adresu — nie trafiają do logów serwera ani nagłówka Referer. */
function fragmentParameter(hash: string, name: string): string | undefined {
  return new URLSearchParams(hash.replace(/^#/, '')).get(name) ?? undefined;
}

export function VerifyEmailPage() {
  const { t } = useI18n();
  const { api } = useSession();
  const token = fragmentParameter(useLocation().hash, 'token');
  const [result, setResult] = useState<'pending' | 'ok' | 'failed'>('pending');
  const started = useRef(false);
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    if (token === undefined) {
      setResult('failed');
      return;
    }
    unwrap(api.client.POST('/v1/auth/verify-email', { body: { token } })).then(
      () => setResult('ok'),
      () => setResult('failed'),
    );
  }, [api, token]);
  return (
    <AuthLayout title={t.verify.title}>
      {result === 'pending' ? (
        <Spinner label={t.common.loading} />
      ) : (
        <EmptyState
          heading={result === 'ok' ? t.verify.success : t.verify.failed}
          actions={<Link to="/login">{t.login.title}</Link>}
        />
      )}
    </AuthLayout>
  );
}

export function ForgotPasswordPage() {
  const { t } = useI18n();
  const { api } = useSession();
  const [email, setEmail] = useState('');
  const [done, setDone] = useState(false);
  const request = useAction(async () => {
    await unwrap(api.client.POST('/v1/auth/password/forgot', { body: { email: email.trim() } }));
    setDone(true);
  });
  return (
    <AuthLayout title={t.forgot.title}>
      {done ? (
        <EmptyState heading={t.forgot.done} actions={<Link to="/login">{t.login.title}</Link>} />
      ) : (
        <form
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault();
            void request.run();
          }}
        >
          <TextField
            label={t.register.email}
            type="email"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
          <FormError code={request.error} />
          <Button type="submit" variant="primary" disabled={request.pending}>
            {t.forgot.submit}
          </Button>
        </form>
      )}
    </AuthLayout>
  );
}

export function ResetPasswordPage() {
  const { t } = useI18n();
  const { api } = useSession();
  const token = fragmentParameter(useLocation().hash, 'token') ?? '';
  const [password, setPassword] = useState('');
  const [done, setDone] = useState(false);
  const reset = useAction(async () => {
    await unwrap(api.client.POST('/v1/auth/password/reset', { body: { token, password } }));
    setDone(true);
  });
  return (
    <AuthLayout title={t.reset.title}>
      {done ? (
        <EmptyState heading={t.reset.done} actions={<Link to="/login">{t.login.title}</Link>} />
      ) : (
        <form
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault();
            void reset.run();
          }}
        >
          <TextField
            label={t.reset.newPassword}
            type="password"
            autoComplete="new-password"
            minLength={12}
            hint={t.register.passwordHint}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />
          <FormError code={reset.error} />
          <Button type="submit" variant="primary" disabled={reset.pending}>
            {t.reset.submit}
          </Button>
        </form>
      )}
    </AuthLayout>
  );
}

/** Powrót z logowania zewnętrznego (OAuth, SSO): jednorazowy kod wymieniany na sesję. */
export function OAuthCompletePage() {
  const { t } = useI18n();
  const { api } = useSession();
  const navigate = useNavigate();
  const complete = useCompleteLogin();
  const { hash } = useLocation();
  const [error, setError] = useState(fragmentParameter(hash, 'error'));
  const started = useRef(false);
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    const code = fragmentParameter(hash, 'code');
    if (code === undefined) {
      setError((current) => current ?? 'oauth_failed');
      return;
    }
    // Kod usuwany z adresu natychmiast — nie zostaje w historii przeglądarki.
    void navigate('/oauth/complete', { replace: true });
    unwrap(
      api.client.POST('/v1/auth/oauth/exchange', { body: { code, device: browserDevice() } }),
    ).then(
      (outcome) => complete(outcome as Parameters<typeof complete>[0]),
      (failure: unknown) =>
        setError((failure as { problem?: { code: string } }).problem?.code ?? 'oauth_failed'),
    );
  }, [api, complete, hash, navigate]);
  return (
    <AuthLayout title={error === undefined ? t.oauthComplete.working : t.oauthComplete.failed}>
      {error === undefined ? (
        <Spinner label={t.oauthComplete.working} />
      ) : (
        <EmptyState
          heading={errorMessage(t, error)}
          actions={<Link to="/login">{t.login.title}</Link>}
        />
      )}
    </AuthLayout>
  );
}
