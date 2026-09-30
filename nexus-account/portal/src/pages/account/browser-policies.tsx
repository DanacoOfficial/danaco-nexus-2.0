import { Button, Card } from '@nexus/react';
import { useEffect, useState } from 'react';
import { unwrap } from '../../api.ts';
import { FormError, ResourceView } from '../../components.tsx';
import { useAction, useResource } from '../../hooks.ts';
import { useI18n } from '../../i18n.tsx';
import { useSession } from '../../session.tsx';

interface Policies {
  URLBlocklist?: string[];
  URLAllowlist?: string[];
  IncognitoModeAvailability?: 0 | 1 | 2;
  PasswordManagerEnabled?: boolean;
  ExtensionInstallBlocklist?: string[];
  ExtensionInstallForcelist?: string[];
  ForceGoogleSafeSearch?: boolean;
  BrowserSignin?: 0 | 1 | 2;
}

interface Form {
  blocklist: string;
  allowlist: string;
  extensionBlocklist: string;
  extensionForcelist: string;
  incognito: string;
  passwordManager: string;
  safeSearch: string;
  signin: string;
}

const lines = (text: string) =>
  text
    .split('\n')
    .map((line) => line.trim())
    .filter((line) => line !== '');

/** Adres aktualizacji Chrome Web Store dla rozszerzeń wymuszonych podanych samym identyfikatorem. */
export const CWS_UPDATE_URL = 'https://clients2.google.com/service/update2/crx';

/** `id` → `id;adres aktualizacji CWS`; wpis z własnym adresem (`id;https://…`) bez zmian. */
export const forcedExtension = (line: string) =>
  line.includes(';') ? line : `${line};${CWS_UPDATE_URL}`;

const toForm = (policies: Policies): Form => ({
  blocklist: (policies.URLBlocklist ?? []).join('\n'),
  allowlist: (policies.URLAllowlist ?? []).join('\n'),
  extensionBlocklist: (policies.ExtensionInstallBlocklist ?? []).join('\n'),
  extensionForcelist: (policies.ExtensionInstallForcelist ?? [])
    .map((entry) => (entry.endsWith(`;${CWS_UPDATE_URL}`) ? entry.split(';')[0] : entry))
    .join('\n'),
  incognito: policies.IncognitoModeAvailability?.toString() ?? '',
  passwordManager: policies.PasswordManagerEnabled?.toString() ?? '',
  safeSearch: policies.ForceGoogleSafeSearch?.toString() ?? '',
  signin: policies.BrowserSignin?.toString() ?? '',
});

/** Formularz → zasady; puste pola i „nie ustawiono” pomijają zasadę. */
export function toPolicies(form: Form): Policies {
  const policies: Policies = {};
  const list = (text: string) => (lines(text).length > 0 ? lines(text) : undefined);
  const level = (value: string) => (value === '' ? undefined : (Number(value) as 0 | 1 | 2));
  const flag = (value: string) => (value === '' ? undefined : value === 'true');
  const entries: [keyof Policies, unknown][] = [
    ['URLBlocklist', list(form.blocklist)],
    ['URLAllowlist', list(form.allowlist)],
    ['ExtensionInstallBlocklist', list(form.extensionBlocklist)],
    ['ExtensionInstallForcelist', list(form.extensionForcelist)?.map(forcedExtension)],
    ['IncognitoModeAvailability', level(form.incognito)],
    ['PasswordManagerEnabled', flag(form.passwordManager)],
    ['ForceGoogleSafeSearch', flag(form.safeSearch)],
    ['BrowserSignin', level(form.signin)],
  ];
  for (const [name, value] of entries) {
    if (value !== undefined) Object.assign(policies, { [name]: value });
  }
  return policies;
}

export function BrowserPoliciesCard({ organizationId }: { organizationId: string }) {
  const { t } = useI18n();
  const { api } = useSession();
  const path = { params: { path: { id: organizationId } } };
  const policies = useResource(
    () => unwrap(api.client.GET('/v1/organizations/{id}/browser-policies', path)),
    [organizationId],
  );
  const [form, setForm] = useState<Form>(toForm({}));
  useEffect(() => {
    if (policies.resource.state === 'ready') setForm(toForm(policies.resource.data as Policies));
  }, [policies.resource]);
  const save = useAction(async () => {
    await unwrap(
      api.client.PUT('/v1/organizations/{id}/browser-policies', {
        ...path,
        body: toPolicies(form),
      }),
    );
    policies.reload();
  });
  const text = (
    name: 'blocklist' | 'allowlist' | 'extensionBlocklist' | 'extensionForcelist',
    label: string,
  ) => (
    <label className="flex flex-col gap-1">
      <span>{label}</span>
      <textarea
        className="nx-field__input"
        rows={4}
        value={form[name]}
        onChange={(event) => setForm({ ...form, [name]: event.target.value })}
      />
    </label>
  );
  const choice = (
    name: 'incognito' | 'passwordManager' | 'safeSearch' | 'signin',
    label: string,
    options: [string, string][],
  ) => (
    <label className="flex flex-col gap-1">
      <span>{label}</span>
      <select
        className="nx-field__input"
        value={form[name]}
        onChange={(event) => setForm({ ...form, [name]: event.target.value })}
      >
        <option value="">{t.organizations.notSet}</option>
        {options.map(([value, caption]) => (
          <option key={value} value={value}>
            {caption}
          </option>
        ))}
      </select>
    </label>
  );
  const onOff: [string, string][] = [
    ['true', t.organizations.on],
    ['false', t.organizations.off],
  ];
  return (
    <Card heading={t.organizations.browserPolicies}>
      <p className="nx-text-muted">{t.organizations.browserPoliciesIntro}</p>
      <ResourceView resource={policies.resource} reload={policies.reload}>
        {() => (
          <form
            className="flex flex-col gap-3"
            onSubmit={(event) => {
              event.preventDefault();
              void save.run();
            }}
          >
            {text('blocklist', t.organizations.policyUrlBlocklist)}
            {text('allowlist', t.organizations.policyUrlAllowlist)}
            {choice('incognito', t.organizations.policyIncognito, [
              ['0', t.organizations.incognito[0]],
              ['1', t.organizations.incognito[1]],
              ['2', t.organizations.incognito[2]],
            ])}
            {choice('passwordManager', t.organizations.policyPasswordManager, onOff)}
            {choice('safeSearch', t.organizations.policySafeSearch, onOff)}
            {choice('signin', t.organizations.policyBrowserSignin, [
              ['0', t.organizations.browserSignin[0]],
              ['1', t.organizations.browserSignin[1]],
              ['2', t.organizations.browserSignin[2]],
            ])}
            {text('extensionBlocklist', t.organizations.policyExtensionBlocklist)}
            {text('extensionForcelist', t.organizations.policyExtensionForcelist)}
            <FormError code={save.error} />
            <div>
              <Button type="submit" variant="primary" disabled={save.pending}>
                {t.common.save}
              </Button>
            </div>
          </form>
        )}
      </ResourceView>
    </Card>
  );
}
