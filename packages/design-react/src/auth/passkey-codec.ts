// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/auth/passkey-codec.ts
// Responsibility:   Implements passkey-codec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/** Opcje logowania kluczem dostępu w JSON (`PublicKeyCredentialRequestOptionsJSON`), pola binarne w base64url. */
export interface PasskeyCredentialDescriptorJson {
  id: string;
  type: "public-key";
  transports?: readonly string[];
}

export interface PasskeyRequestOptionsJson {
  challenge: string;
  timeout?: number;
  rpId?: string;
  allowCredentials?: readonly PasskeyCredentialDescriptorJson[];
  userVerification?: "required" | "preferred" | "discouraged";
  extensions?: Record<string, unknown>;
}

/** Interfejs opisuje asercję zwracaną serwerowi tożsamości: pola binarne są w base64url. */
export interface PasskeyAssertionJson {
  id: string;
  rawId: string;
  type: "public-key";
  authenticatorAttachment?: string;
  clientExtensionResults: Record<string, unknown>;
  response: {
    authenticatorData: string;
    clientDataJSON: string;
    signature: string;
    userHandle?: string;
  };
}

/** Dekoduje base64url na bufor bajtów. */
export function base64UrlToBuffer(value: string): ArrayBuffer {
  const base64 = value.replace(/-/g, "+").replace(/_/g, "/");
  const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), "=");
  const binary = atob(padded);
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index);
  }
  return bytes.buffer;
}

/** Koduje bajty jako base64url bez dopełnienia. */
export function bufferToBase64Url(buffer: ArrayBuffer): string {
  let binary = "";
  for (const byte of new Uint8Array(buffer)) binary += String.fromCharCode(byte);
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

/** Zamienia opcje z JSON na postać wymaganą przez `navigator.credentials.get`. */
export function requestOptionsFromJson(
  options: PasskeyRequestOptionsJson,
): PublicKeyCredentialRequestOptions {
  const result: PublicKeyCredentialRequestOptions = {
    challenge: base64UrlToBuffer(options.challenge),
  };
  if (options.timeout !== undefined) result.timeout = options.timeout;
  if (options.rpId !== undefined) result.rpId = options.rpId;
  if (options.userVerification !== undefined) result.userVerification = options.userVerification;
  if (options.extensions !== undefined) result.extensions = options.extensions;
  if (options.allowCredentials !== undefined) {
    result.allowCredentials = options.allowCredentials.map((descriptor) => ({
      id: base64UrlToBuffer(descriptor.id),
      type: descriptor.type,
      ...(descriptor.transports
        ? { transports: descriptor.transports as AuthenticatorTransport[] }
        : {}),
    }));
  }
  return result;
}

/** Zamienia poświadczenie z przeglądarki na asercję w JSON dla `POST /api/identity/v1/sessions/passkey`. */
export function assertionToJson(credential: PublicKeyCredential): PasskeyAssertionJson {
  const response = credential.response as AuthenticatorAssertionResponse;
  const assertion: PasskeyAssertionJson = {
    id: credential.id,
    rawId: bufferToBase64Url(credential.rawId),
    type: "public-key",
    clientExtensionResults: { ...credential.getClientExtensionResults() },
    response: {
      authenticatorData: bufferToBase64Url(response.authenticatorData),
      clientDataJSON: bufferToBase64Url(response.clientDataJSON),
      signature: bufferToBase64Url(response.signature),
    },
  };
  if (credential.authenticatorAttachment) {
    assertion.authenticatorAttachment = credential.authenticatorAttachment;
  }
  if (response.userHandle) {
    assertion.response.userHandle = bufferToBase64Url(response.userHandle);
  }
  return assertion;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
