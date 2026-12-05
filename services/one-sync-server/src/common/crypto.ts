// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/common/crypto.ts
// Responsibility:   Implements crypto.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { createCipheriv, createDecipheriv, randomBytes } from 'node:crypto';

/**
 * Koperta szyfrowania pól wrażliwych ma układ: [wersja 1 B][długość kid 1 B][kid][IV 12 B][tag 16 B][szyfrogram].
 * Identyfikator klucza w kopercie pozwala dodać nowy klucz (szyfruje on nowe dane) i deszyfrować stare,
 * dopóki re-szyfrowanie nie zakończy rotacji.
 */
const ENVELOPE_VERSION = 1;

export interface DataKey {
  readonly id: string;
  readonly key: Buffer;
}

export class FieldCipher {
  private readonly keys: Map<string, Buffer>;
  private readonly active: DataKey;

  constructor(keys: readonly DataKey[]) {
    const [first] = keys;
    if (first === undefined) throw new Error('Wymagany co najmniej jeden klucz szyfrowania danych');
    for (const key of keys) {
      if (key.key.length !== 32) throw new Error(`Klucz ${key.id} musi mieć 32 bajty`);
    }
    this.active = first;
    this.keys = new Map(keys.map((key) => [key.id, key.key]));
  }

  encrypt(plaintext: Buffer, associatedData: string): Buffer {
    const iv = randomBytes(12);
    const cipher = createCipheriv('aes-256-gcm', this.active.key, iv);
    cipher.setAAD(Buffer.from(associatedData));
    const ciphertext = Buffer.concat([cipher.update(plaintext), cipher.final()]);
    const kid = Buffer.from(this.active.id);
    return Buffer.concat([
      Buffer.from([ENVELOPE_VERSION, kid.length]),
      kid,
      iv,
      cipher.getAuthTag(),
      ciphertext,
    ]);
  }

  /** `associatedData` wiąże szyfrogram z właścicielem (na przykład `sync-keystore:<userId>`) — przeniesienie wartości do innego rekordu nie przejdzie weryfikacji. */
  decrypt(envelope: Buffer, associatedData: string): Buffer {
    if (envelope[0] !== ENVELOPE_VERSION) throw new Error('Nieznana wersja koperty szyfrowania');
    const kidLength = envelope[1] ?? 0;
    const kid = envelope.subarray(2, 2 + kidLength).toString();
    const key = this.keys.get(kid);
    if (key === undefined) throw new Error(`Brak klucza szyfrowania ${kid}`);
    const offset = 2 + kidLength;
    // Stała długość znacznika: obcięta koperta nie może przejść weryfikacji krótszym znacznikiem.
    const decipher = createDecipheriv('aes-256-gcm', key, envelope.subarray(offset, offset + 12), {
      authTagLength: 16,
    });
    decipher.setAAD(Buffer.from(associatedData));
    decipher.setAuthTag(envelope.subarray(offset + 12, offset + 28));
    return Buffer.concat([decipher.update(envelope.subarray(offset + 28)), decipher.final()]);
  }

  keyIdOf(envelope: Buffer): string {
    return envelope.subarray(2, 2 + (envelope[1] ?? 0)).toString();
  }

  get activeKeyId(): string {
    return this.active.id;
  }
}

export function randomToken(bytes = 32): string {
  return randomBytes(bytes).toString('base64url');
}

export const FIELD_CIPHER = Symbol('FIELD_CIPHER');

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
