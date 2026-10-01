import { Button, TextField } from '@nexus/react';
import { startAuthentication } from '@simplewebauthn/browser';
import { useState } from 'react';
import { Navigate, useLocation } from 'react-router';
import { unwrap } from '../../api.ts';
import { AuthLayout, FormError } from '../../components.tsx';
import { useAction } from '../../hooks.ts';
import { useI18n } from '../../i18n.tsx';
import { useSession } from '../../session.tsx';
import { useCompleteLogin, type MfaState } from './login.tsx';

type Method = MfaState['methods'][number];

export function MfaPage() {
  const state = useLocation().state as MfaState | null;
  return state === null ? <Navigate to="/login" replace /> : <MfaForm state={state} />;
}

function MfaForm({ state }: { state: MfaState }) {
  const { t } = useI18n();
  const { api } = useSession();
  const complete = useCompleteLogin();
  const [method, setMethod] = useState<Method | undefined>(state.methods[0]);
  const [code, setCode] = useState('');

  const verify = useAction(async () => {
    const challengeId = state.challengeId;
    if (method === 'passkey') {
      const options = await unwrap(
        api.client.POST('/v1/auth/mfa/passkey/options', { body: { challengeId } }),
      );
      const response = await startAuthentication({ optionsJSON: options as never });
      const tokens = await unwrap(
        api.client.POST('/v1/auth/mfa/passkey', {
          body: { challengeId, response: response as never },
        }),
      );
      complete({ mfaRequired: false, tokens });
      return;
    }
    const path = method === 'recovery' ? '/v1/auth/mfa/recovery' : '/v1/auth/mfa/totp';
    const tokens = await unwrap(
      api.client.POST(path, { body: { challengeId, code: code.trim() } }),
    );
    complete({ mfaRequired: false, tokens });
  });

  const switchLabels: Record<Method, string> = {
    passkey: t.mfa.usePasskey,
    totp: t.mfa.useTotp,
    recovery: t.mfa.useRecovery,
  };

  return (
    <AuthLayout title={t.mfa.title}>
      <form
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          void verify.run();
        }}
      >
        <p className="nx-text-muted">{t.mfa.description}</p>
        {method === 'passkey' ? null : (
          <TextField
            label={method === 'recovery' ? t.mfa.recoveryCode : t.mfa.totpCode}
            inputMode={method === 'recovery' ? 'text' : 'numeric'}
            autoComplete="one-time-code"
            value={code}
            onChange={(event) => setCode(event.target.value)}
            required
          />
        )}
        <FormError code={verify.error} />
        <Button type="submit" variant="primary" disabled={verify.pending}>
          {method === 'passkey' ? t.mfa.usePasskey : t.mfa.submit}
        </Button>
        <div className="flex flex-wrap gap-2">
          {state.methods
            .filter((candidate) => candidate !== method)
            .map((candidate) => (
              <Button
                key={candidate}
                variant="ghost"
                onClick={() => {
                  setMethod(candidate);
                  setCode('');
                  verify.setError(undefined);
                }}
              >
                {switchLabels[candidate]}
              </Button>
            ))}
        </div>
      </form>
    </AuthLayout>
  );
}
