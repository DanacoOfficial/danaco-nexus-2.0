// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/tests/auth/passkey.test.tsx
// Responsibility:   Implements passkey.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  PasskeyButton,
  assertionToJson,
  base64UrlToBuffer,
  bufferToBase64Url,
  requestOptionsFromJson,
  type PasskeyRequestOptionsJson,
} from "../../src/auth/index.ts";
import { click, mount, q, qa } from "../support/dom.tsx";
import { clearWebAuthn, flush, stubWebAuthn } from "./support.tsx";

const OPTIONS: PasskeyRequestOptionsJson = {
  challenge: "AQIDBA",
  rpId: "danaco-nexus.pl",
  userVerification: "preferred",
  allowCredentials: [{ id: "BQYH", type: "public-key", transports: ["internal"] }],
};

function bytes(...values: number[]): ArrayBuffer {
  return new Uint8Array(values).buffer;
}

function fakeCredential(): unknown {
  return {
    id: "BQYH",
    rawId: bytes(5, 6, 7),
    type: "public-key",
    authenticatorAttachment: "platform",
    getClientExtensionResults: () => ({}),
    response: {
      authenticatorData: bytes(1, 2),
      clientDataJSON: bytes(3, 4),
      signature: bytes(251, 255),
      userHandle: bytes(9),
    },
  };
}

afterEach(() => {
  clearWebAuthn();
});

describe("kodek WebAuthn", () => {
  it("base64url odwraca się bez dopełnienia i ze znakami - oraz _", () => {
    const original = bytes(251, 255, 254, 1);
    const encoded = bufferToBase64Url(original);
    expect(encoded).toBe("-__-AQ");
    expect([...new Uint8Array(base64UrlToBuffer(encoded))]).toEqual([251, 255, 254, 1]);
  });

  it("opcje JSON zamieniają challenge i identyfikatory poświadczeń na ArrayBuffer", () => {
    const converted = requestOptionsFromJson(OPTIONS);
    expect(converted.challenge).toBeInstanceOf(ArrayBuffer);
    expect([...new Uint8Array(converted.challenge as ArrayBuffer)]).toEqual([1, 2, 3, 4]);
    expect(converted.rpId).toBe("danaco-nexus.pl");
    expect(converted.allowCredentials?.[0]?.id).toBeInstanceOf(ArrayBuffer);
    expect(converted.allowCredentials?.[0]?.transports).toEqual(["internal"]);
  });

  it("pomija opcje, których nie podano", () => {
    expect(Object.keys(requestOptionsFromJson({ challenge: "AQ" }))).toEqual(["challenge"]);
  });

  it("asercja w JSON ma pola binarne w base64url", () => {
    const json = assertionToJson(fakeCredential() as PublicKeyCredential);
    expect(json).toMatchObject({
      id: "BQYH",
      rawId: "BQYH",
      type: "public-key",
      authenticatorAttachment: "platform",
      response: {
        authenticatorData: "AQI",
        clientDataJSON: "AwQ",
        signature: "-_8",
        userHandle: "CQ",
      },
    });
  });
});

describe("PasskeyButton", () => {
  it("jest ukryty bez window.PublicKeyCredential", async () => {
    mount(<PasskeyButton getOptions={() => Promise.resolve(OPTIONS)} onAssertion={vi.fn()} />);
    await flush();
    expect(qa("button")).toHaveLength(0);
  });

  it("przekazuje challenge jako ArrayBuffer i zwraca asercję w JSON", async () => {
    const get = vi.fn(() => Promise.resolve(fakeCredential()));
    stubWebAuthn(get);
    const onAssertion = vi.fn();
    mount(<PasskeyButton getOptions={() => Promise.resolve(OPTIONS)} onAssertion={onAssertion} />);
    await flush();
    expect(q("button").textContent).toContain("Zaloguj się kluczem dostępu");
    click(q("button"));
    await flush();
    const call = get.mock.calls[0] as unknown as [CredentialRequestOptions];
    expect(call[0].publicKey?.challenge).toBeInstanceOf(ArrayBuffer);
    expect(onAssertion).toHaveBeenCalledOnce();
    expect(onAssertion.mock.calls[0]?.[0]).toMatchObject({
      id: "BQYH",
      response: { signature: "-_8" },
    });
  });

  it("w trybie drugiego składnika ma własną etykietę", async () => {
    stubWebAuthn(() => Promise.resolve(null));
    mount(
      <PasskeyButton
        variant="second-factor"
        getOptions={() => Promise.resolve(OPTIONS)}
        onAssertion={vi.fn()}
      />,
    );
    await flush();
    expect(q("button").textContent).toContain("Użyj klucza dostępu");
  });

  it("anulowanie okna przeglądarki zgłasza cancelled i nie pokazuje błędu", async () => {
    stubWebAuthn(() => Promise.reject(new DOMException("anulowano", "NotAllowedError")));
    const onError = vi.fn();
    mount(
      <PasskeyButton
        getOptions={() => Promise.resolve(OPTIONS)}
        onAssertion={vi.fn()}
        onError={onError}
      />,
    );
    await flush();
    click(q("button"));
    await flush();
    expect(onError.mock.calls[0]?.[0]).toMatchObject({ reason: "cancelled" });
    expect(qa('[role="alert"]')).toHaveLength(0);
  });

  it("inny błąd pokazuje komunikat i zgłasza failed", async () => {
    stubWebAuthn(() => Promise.reject(new Error("awaria")));
    const onError = vi.fn();
    mount(
      <PasskeyButton
        getOptions={() => Promise.resolve(OPTIONS)}
        onAssertion={vi.fn()}
        onError={onError}
      />,
    );
    await flush();
    click(q("button"));
    await flush();
    expect(onError.mock.calls[0]?.[0]).toMatchObject({ reason: "failed" });
    expect(q('[role="alert"]').textContent).toContain("Nie udało się użyć klucza dostępu");
  });

  it("błąd pobrania opcji też kończy się komunikatem", async () => {
    stubWebAuthn(() => Promise.resolve(null));
    mount(
      <PasskeyButton
        getOptions={() => Promise.reject(new Error("brak sieci"))}
        onAssertion={vi.fn()}
      />,
    );
    await flush();
    click(q("button"));
    await flush();
    expect(q('[role="alert"]')).toBeTruthy();
  });

  it("tryb conditional uruchamia żądanie z mediation=conditional, gdy przeglądarka je obsługuje", async () => {
    const get = vi.fn(() => new Promise(() => undefined));
    stubWebAuthn(get);
    Object.defineProperty(window, "PublicKeyCredential", {
      configurable: true,
      value: { isConditionalMediationAvailable: () => Promise.resolve(true) },
    });
    mount(
      <PasskeyButton
        conditional
        getOptions={() => Promise.resolve(OPTIONS)}
        onAssertion={vi.fn()}
      />,
    );
    await flush();
    await flush();
    await flush();
    const call = get.mock.calls[0] as unknown as [CredentialRequestOptions];
    expect(call[0].mediation).toBe("conditional");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
