import { readFileSync } from 'node:fs';
import { randomBytes } from 'node:crypto';
import { inflateRawSync } from 'node:zlib';
import { SignedXml } from 'xml-crypto';

/**
 * Testowy IdP SAML 2.0: odczytuje AuthnRequest z adresu przekierowania (HTTP-Redirect)
 * i wystawia odpowiedź z podpisaną asercją (RSA-SHA256, exc-c14n), jak ADFS, Entra ID czy Okta.
 */
const fixtures = new URL('./fixtures/', import.meta.url);
export const IDP_KEY = readFileSync(new URL('saml-idp.key', fixtures), 'utf8');
export const IDP_CERT = readFileSync(new URL('saml-idp.crt', fixtures), 'utf8');
export const IDP_ISSUER = 'https://idp.firma.test/saml';
export const IDP_ENTRY_POINT = 'https://idp.firma.test/sso';

export interface SamlRequestInfo {
  id: string;
  acs: string;
  issuer: string;
}

export function readAuthnRequest(redirectUrl: string): SamlRequestInfo {
  const encoded = new URL(redirectUrl).searchParams.get('SAMLRequest') ?? '';
  const xml = inflateRawSync(Buffer.from(encoded, 'base64')).toString();
  const attribute = (name: string) => new RegExp(`${name}="([^"]+)"`).exec(xml)?.[1] ?? '';
  return {
    id: attribute('ID'),
    acs: attribute('AssertionConsumerServiceURL'),
    issuer: /<saml:Issuer[^>]*>([^<]+)<\/saml:Issuer>/.exec(xml)?.[1] ?? '',
  };
}

export interface AssertionOptions {
  nameId: string;
  email?: string;
  displayName?: string;
  sign?: boolean;
  audience?: string;
}

export function samlResponse(request: SamlRequestInfo, options: AssertionOptions): string {
  const now = new Date();
  const later = new Date(now.getTime() + 5 * 60_000);
  const id = (prefix: string) => `${prefix}${randomBytes(12).toString('hex')}`;
  const assertionId = id('_a');
  const attributes = [
    options.email === undefined
      ? ''
      : `<saml:Attribute Name="email"><saml:AttributeValue>${options.email}</saml:AttributeValue></saml:Attribute>`,
    options.displayName === undefined
      ? ''
      : `<saml:Attribute Name="displayName"><saml:AttributeValue>${options.displayName}</saml:AttributeValue></saml:Attribute>`,
  ].join('');
  const xml =
    `<samlp:Response xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol" xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion" ID="${id('_r')}" Version="2.0" IssueInstant="${now.toISOString()}" Destination="${request.acs}" InResponseTo="${request.id}">` +
    `<saml:Issuer>${IDP_ISSUER}</saml:Issuer>` +
    `<samlp:Status><samlp:StatusCode Value="urn:oasis:names:tc:SAML:2.0:status:Success"/></samlp:Status>` +
    `<saml:Assertion ID="${assertionId}" Version="2.0" IssueInstant="${now.toISOString()}">` +
    `<saml:Issuer>${IDP_ISSUER}</saml:Issuer>` +
    `<saml:Subject><saml:NameID Format="urn:oasis:names:tc:SAML:2.0:nameid-format:persistent">${options.nameId}</saml:NameID>` +
    `<saml:SubjectConfirmation Method="urn:oasis:names:tc:SAML:2.0:cm:bearer"><saml:SubjectConfirmationData NotOnOrAfter="${later.toISOString()}" Recipient="${request.acs}" InResponseTo="${request.id}"/></saml:SubjectConfirmation></saml:Subject>` +
    `<saml:Conditions NotBefore="${now.toISOString()}" NotOnOrAfter="${later.toISOString()}"><saml:AudienceRestriction><saml:Audience>${options.audience ?? request.issuer}</saml:Audience></saml:AudienceRestriction></saml:Conditions>` +
    `<saml:AuthnStatement AuthnInstant="${now.toISOString()}" SessionIndex="${id('_s')}"><saml:AuthnContext><saml:AuthnContextClassRef>urn:oasis:names:tc:SAML:2.0:ac:classes:PasswordProtectedTransport</saml:AuthnContextClassRef></saml:AuthnContext></saml:AuthnStatement>` +
    `<saml:AttributeStatement>${attributes}</saml:AttributeStatement>` +
    `</saml:Assertion></samlp:Response>`;
  if (options.sign === false) return Buffer.from(xml).toString('base64');
  const signature = new SignedXml({
    privateKey: IDP_KEY,
    publicCert: IDP_CERT,
    signatureAlgorithm: 'http://www.w3.org/2001/04/xmldsig-more#rsa-sha256',
    canonicalizationAlgorithm: 'http://www.w3.org/2001/10/xml-exc-c14n#',
  });
  signature.addReference({
    xpath: `//*[local-name(.)='Assertion']`,
    transforms: [
      'http://www.w3.org/2000/09/xmldsig#enveloped-signature',
      'http://www.w3.org/2001/10/xml-exc-c14n#',
    ],
    digestAlgorithm: 'http://www.w3.org/2001/04/xmlenc#sha256',
  });
  signature.computeSignature(xml, {
    location: {
      reference: `//*[local-name(.)='Assertion']/*[local-name(.)='Issuer']`,
      action: 'after',
    },
  });
  return Buffer.from(signature.getSignedXml()).toString('base64');
}
