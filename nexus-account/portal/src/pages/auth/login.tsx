import { Button, TextField } from '@nexus/react';
import { startAuthentication } from '@simplewebauthn/browser';
import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { unwrap } from '../../api.ts';
import { AuthLayout, FormError } from '../../components.tsx';
import { useAction, useResource } from '../../hooks.ts';
import { useI18n } from '../../i18n.tsx';
import { useSession } from '../../session.tsx';
import { browserDevice } from '../../device.ts';

export interface MfaState {
  readonly challengeId: string;
  readonly methods: readonly ('totp' | 'passkey' | 'recovery')[];
}

type LoginOutcome =
  | { mfaRequired: false; tokens: { accessToken: string } }
  | { mfaRequired: true; challengeId: string; methods: MfaState['methods'] };

/** Wspólne zakończenie logowania: sesja albo przejście do drugiego składnika. */
export function useCompleteLogin() {
  const { signedIn } = useSession();
  const navigate = useNavigate();
  return (outcome: LoginOutcome) => {
    if (outcome.mfaRequired) {
      void navigate('/mfa', {
        state: { challengeId: outcome.challengeId, methods: outcome.methods },
      });
      return;
    }
    signedIn(outcome.tokens.accessToken);
    void navigate('/', { replace: true });
  };
}

export function LoginPage() {
  const { t } = useI18n();
  const { api, signedIn } = useSession();
  const navigate = useNavigate();
  const complete = useCompleteLogin();
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [businessEmail, setBusinessEmail] = useState('');
  const [ssoMissing, setSsoMissing] = useState(false);
  const { resource: providers } = useResource(() =>
    unwrap(api.client.GET('/v1/auth/oauth/providers')),
  );

  const passwordLogin = useAction(async () => {
    const outcome = await unwrap(
      api.client.POST('/v1/auth/login', {
        body: { identifier, password, device: browserDevice() },
      }),
    );
    complete(outcome as LoginOutcome);
  });

  const passkeyLogin = useAction(async () => {
    const { ceremonyId, options } = await unwrap(api.client.POST('/v1/auth/passkey/options'));
    const response = await startAuthentication({ optionsJSON: options as never });
    const tokens = await unwrap(
      api.client.POST('/v1/auth/passkey', {
        body: { ceremonyId, response: response as never, device: browserDevice() },
      }),
    );
    signedIn(tokens.accessToken);
    void navigate('/', { replace: true });
  });

  const businessLogin = useAction(async () => {
    const { connection } = await unwrap(
      api.client.POST('/v1/auth/sso/discover', { body: { email: businessEmail } }),
    );
    setSsoMissing(connection === null);
    if (connection !== null)
      window.location.assign(`/v1/auth/sso/${connection.connectionId}/start`);
  });

  const submit = (event: FormEvent) => {
    event.preventDefault();
    void passwordLogin.run();
  };

  return (
    <AuthLayout title={t.login.title}>
      <form className="flex flex-col gap-4" onSubmit={submit} noValidate>
        <TextField
          label={t.login.identifier}
          autoComplete="username webauthn"
          value={identifier}
          onChange={(event) => setIdentifier(event.target.value)}
          required
        />
        <TextField
          label={t.login.password}
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          required
        />
        <FormError code={passwordLogin.error ?? passkeyLogin.error} />
        <Button type="submit" variant="primary" disabled={passwordLogin.pending}>
          {t.login.submit}
        </Button>
        <Button onClick={() => void passkeyLogin.run()} disabled={passkeyLogin.pending}>
          {t.login.passkey}
        </Button>
        <div className="flex flex-wrap justify-between gap-2 text-sm">
          <Link to="/forgot-password">{t.login.forgot}</Link>
          <Link to="/register">{t.login.register}</Link>
        </div>
      </form>

      {providers.state === 'ready' && providers.data.providers.length > 0 ? (
        <div className="mt-6 flex flex-col gap-3">
          <p className="nx-text-muted text-sm">{t.login.orContinueWith}</p>
          <div className="flex flex-wrap gap-2">
            {providers.data.providers.map((provider) => (
              <a
                key={provider}
                className="nx-button nx-control"
                data-variant="secondary"
                data-size="medium"
                href={`/v1/auth/oauth/${provider}/start`}
              >
                {t.login.providers[provider]}
              </a>
            ))}
          </div>
        </div>
      ) : null}

      <form
        className="mt-6 flex flex-col gap-3"
        aria-label={t.login.business}
        onSubmit={(event) => {
          event.preventDefault();
          void businessLogin.run();
        }}
      >
        <TextField
          label={t.login.businessEmail}
          type="email"
          autoComplete="email"
          value={businessEmail}
          onChange={(event) => setBusinessEmail(event.target.value)}
          {...(ssoMissing ? { error: t.login.noSso } : {})}
        />
        <FormError code={businessLogin.error} />
        <Button type="submit" disabled={businessLogin.pending}>
          {t.login.business}
        </Button>
      </form>
    </AuthLayout>
  );
}
