import { Badge, Button, Card, EmptyState, Switch, TextField } from '@nexus/react';
import { useState } from 'react';
import { Link, useParams } from 'react-router';
import { unwrap } from '../../api.ts';
import { FormError, ResourceView } from '../../components.tsx';
import { useAction, useResource } from '../../hooks.ts';
import { useI18n } from '../../i18n.tsx';
import { useSession } from '../../session.tsx';
import { BrowserPoliciesCard } from './browser-policies.tsx';

export function OrganizationsPage() {
  const { t } = useI18n();
  const { api } = useSession();
  const { resource, reload } = useResource(() => unwrap(api.client.GET('/v1/organizations')));
  const [form, setForm] = useState({ name: '', slug: '' });
  const create = useAction(async () => {
    await unwrap(
      api.client.POST('/v1/organizations', {
        body: { name: form.name.trim(), slug: form.slug.trim() },
      }),
    );
    setForm({ name: '', slug: '' });
    reload();
  });
  return (
    <>
      <h1 className="text-2xl font-semibold">{t.organizations.title}</h1>
      <Card>
        <ResourceView resource={resource} reload={reload}>
          {({ items }) =>
            items.length === 0 ? (
              <EmptyState heading={t.organizations.empty} />
            ) : (
              <ul className="m-0 list-none p-0">
                {items.map((organization) => (
                  <li key={organization.id} className="list-row">
                    <Link to={`/organizations/${organization.id}`}>{organization.name}</Link>
                    <Badge>{t.organizations.roles[organization.role]}</Badge>
                  </li>
                ))}
              </ul>
            )
          }
        </ResourceView>
      </Card>
      <Card heading={t.organizations.create}>
        <form
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault();
            void create.run();
          }}
        >
          <TextField
            label={t.organizations.name}
            value={form.name}
            onChange={(event) => setForm({ ...form, name: event.target.value })}
            required
          />
          <TextField
            label={t.organizations.slug}
            value={form.slug}
            pattern="[a-z0-9][a-z0-9-]{1,48}[a-z0-9]"
            onChange={(event) => setForm({ ...form, slug: event.target.value.toLowerCase() })}
            required
          />
          <FormError code={create.error} />
          <div>
            <Button type="submit" variant="primary" disabled={create.pending}>
              {t.organizations.create}
            </Button>
          </div>
        </form>
      </Card>
    </>
  );
}

type Protocol = 'oidc' | 'saml';

function ConnectionForm({
  organizationId,
  protocol,
  onCreated,
}: {
  organizationId: string;
  protocol: Protocol;
  onCreated: () => void;
}) {
  const { t } = useI18n();
  const { api } = useSession();
  const empty = {
    issuer: '',
    clientId: '',
    clientSecret: '',
    entryPoint: '',
    idpIssuer: '',
    idpCert: '',
  };
  const [values, setValues] = useState(empty);
  const field = (name: keyof typeof empty) => ({
    value: values[name],
    onChange: (event: { target: { value: string } }) =>
      setValues({ ...values, [name]: event.target.value }),
    required: true,
  });
  const create = useAction(async () => {
    const body =
      protocol === 'oidc'
        ? {
            protocol,
            issuer: values.issuer,
            clientId: values.clientId,
            clientSecret: values.clientSecret,
          }
        : {
            protocol,
            entryPoint: values.entryPoint,
            idpIssuer: values.idpIssuer,
            idpCert: values.idpCert,
          };
    await unwrap(
      api.client.POST('/v1/organizations/{id}/sso', {
        params: { path: { id: organizationId } },
        body,
      }),
    );
    setValues(empty);
    onCreated();
  });
  return (
    <form
      className="flex flex-col gap-3"
      onSubmit={(event) => {
        event.preventDefault();
        void create.run();
      }}
    >
      {protocol === 'oidc' ? (
        <>
          <TextField label={t.organizations.issuer} type="url" {...field('issuer')} />
          <TextField label={t.organizations.clientId} {...field('clientId')} />
          <TextField
            label={t.organizations.clientSecret}
            type="password"
            autoComplete="off"
            {...field('clientSecret')}
          />
        </>
      ) : (
        <>
          <TextField label={t.organizations.entryPoint} type="url" {...field('entryPoint')} />
          <TextField label={t.organizations.idpIssuer} {...field('idpIssuer')} />
          <label className="flex flex-col gap-1">
            <span>{t.organizations.idpCert}</span>
            <textarea className="nx-field__input" rows={6} {...field('idpCert')} />
          </label>
        </>
      )}
      <FormError code={create.error} />
      <div>
        <Button type="submit" variant="primary" disabled={create.pending}>
          {protocol === 'oidc' ? t.organizations.addOidc : t.organizations.addSaml}
        </Button>
      </div>
    </form>
  );
}

export function OrganizationPage() {
  const { t } = useI18n();
  const { api } = useSession();
  const { id = '' } = useParams();
  const path = { params: { path: { id } } };
  const organization = useResource(
    () => unwrap(api.client.GET('/v1/organizations/{id}', path)),
    [id],
  );
  const members = useResource(
    () => unwrap(api.client.GET('/v1/organizations/{id}/members', path)),
    [id],
  );
  const isAdmin =
    organization.resource.state === 'ready' && organization.resource.data.role !== 'member';
  const connections = useResource(
    () =>
      isAdmin
        ? unwrap(api.client.GET('/v1/organizations/{id}/sso', path))
        : Promise.resolve({ items: [] }),
    [id, isAdmin],
  );
  const [domain, setDomain] = useState('');
  const [protocol, setProtocol] = useState<Protocol>('oidc');

  const saveDomain = useAction(async () => {
    await unwrap(
      api.client.PUT('/v1/organizations/{id}/domain', { ...path, body: { domain: domain.trim() } }),
    );
    organization.reload();
  });
  const verify = useAction(async () => {
    await unwrap(api.client.POST('/v1/organizations/{id}/domain/verify', path));
    organization.reload();
  });
  const toggle = useAction(async (connectionId: string, enabled: boolean) => {
    await unwrap(
      api.client.PATCH('/v1/organizations/{id}/sso/{connectionId}', {
        params: { path: { id, connectionId } },
        body: { enabled },
      }),
    );
    connections.reload();
  });

  return (
    <ResourceView resource={organization.resource} reload={organization.reload}>
      {(org) => (
        <>
          <h1 className="text-2xl font-semibold">
            {org.name} <Badge>{t.organizations.roles[org.role]}</Badge>
          </h1>
          <Card heading={t.organizations.domain}>
            {org.domainVerified ? (
              <p>
                {org.domain} <Badge tone="success">{t.organizations.domainVerified}</Badge>
              </p>
            ) : null}
            {org.domainVerificationRecord === null ? null : (
              <div className="flex flex-col gap-2">
                <p>{t.organizations.domainInstructions}</p>
                <p className="nx-code">{org.domainVerificationRecord.name}</p>
                <p className="nx-code">{org.domainVerificationRecord.value}</p>
                <div>
                  <Button onClick={() => void verify.run()} disabled={verify.pending}>
                    {t.organizations.verifyDomain}
                  </Button>
                </div>
              </div>
            )}
            {org.role === 'member' ? null : (
              <form
                className="flex flex-wrap items-end gap-3"
                onSubmit={(event) => {
                  event.preventDefault();
                  void saveDomain.run();
                }}
              >
                <TextField
                  label={t.organizations.domain}
                  value={domain}
                  onChange={(event) => setDomain(event.target.value)}
                  required
                />
                <Button type="submit" disabled={saveDomain.pending}>
                  {t.organizations.setDomain}
                </Button>
              </form>
            )}
            <FormError code={saveDomain.error ?? verify.error} />
          </Card>
          <Card heading={t.organizations.members}>
            <ResourceView resource={members.resource} reload={members.reload}>
              {({ items }) => (
                <ul className="m-0 list-none p-0">
                  {items.map((member) => (
                    <li key={member.userId} className="list-row">
                      <span>
                        {member.displayName}{' '}
                        <span className="nx-text-muted text-sm">{member.email}</span>
                      </span>
                      <Badge>{t.organizations.roles[member.role]}</Badge>
                    </li>
                  ))}
                </ul>
              )}
            </ResourceView>
          </Card>
          {isAdmin ? (
            <Card heading={t.organizations.sso}>
              {org.domainVerified ? null : (
                <p className="nx-text-muted">{t.organizations.ssoRequiresDomain}</p>
              )}
              <ResourceView resource={connections.resource} reload={connections.reload}>
                {({ items }) => (
                  <ul className="m-0 list-none p-0">
                    {items.map((connection) => (
                      <li key={connection.id} className="list-row">
                        <span>
                          {connection.protocol.toUpperCase()}{' '}
                          {connection.protocol === 'saml' ? (
                            <a href={`/v1/auth/sso/${connection.id}/saml/metadata`}>
                              {t.organizations.metadata}
                            </a>
                          ) : null}
                        </span>
                        <Switch
                          checked={connection.enabled}
                          label={t.organizations.enabled}
                          onChange={(enabled) => void toggle.run(connection.id, enabled)}
                        />
                      </li>
                    ))}
                  </ul>
                )}
              </ResourceView>
              <FormError code={toggle.error} />
              <div className="flex gap-2" role="group" aria-label={t.organizations.sso}>
                <Button
                  variant={protocol === 'oidc' ? 'primary' : 'secondary'}
                  aria-pressed={protocol === 'oidc'}
                  onClick={() => setProtocol('oidc')}
                >
                  OIDC
                </Button>
                <Button
                  variant={protocol === 'saml' ? 'primary' : 'secondary'}
                  aria-pressed={protocol === 'saml'}
                  onClick={() => setProtocol('saml')}
                >
                  SAML 2.0
                </Button>
              </div>
              <ConnectionForm
                organizationId={id}
                protocol={protocol}
                onCreated={connections.reload}
              />
            </Card>
          ) : null}
          {isAdmin ? <BrowserPoliciesCard organizationId={id} /> : null}
        </>
      )}
    </ResourceView>
  );
}
