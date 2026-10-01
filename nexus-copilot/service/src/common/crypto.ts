import { createCipheriv, createDecipheriv, randomBytes } from 'node:crypto';

/**
 * Koperta szyfrowania pól wrażliwych: [wersja 1 B][długość kid 1 B][kid][IV 12 B][tag 16 B][szyfrogram].
 * Identyfikator klucza w kopercie pozwala dodać nowy klucz (szyfruje on nowe dane) i deszyfrować stare,
 * dopóki re-szyfrowanie nie zakończy rotacji. Format zgodny z Nexus Account.
 */
const ENVELOPE_VERSION = 1;

export interface DataKey {
  readonly id: string;
  readonly key: Buffer;
}

export class FieldCipher {
  private readonly keys: Map<string, Buffer>;
  private readonly active: DataKey;

  constructor(keys: readonly [DataKey, ...DataKey[]] | readonly DataKey[]) {
    this.active = keys[0] as DataKey;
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

  /** `associatedData` wiąże szyfrogram z właścicielem (`provider-key:<userId>:<dostawca>`). */
  decrypt(envelope: Buffer, associatedData: string): Buffer {
    const kidLength = envelope.readUInt8(1);
    const key = this.keys.get(envelope.subarray(2, 2 + kidLength).toString());
    if (envelope[0] !== ENVELOPE_VERSION || key === undefined) {
      throw new Error('Nieznana koperta albo klucz szyfrowania');
    }
    const offset = 2 + kidLength;
    // Stała długość znacznika: obcięta koperta nie może przejść weryfikacji krótszym znacznikiem.
    const decipher = createDecipheriv('aes-256-gcm', key, envelope.subarray(offset, offset + 12), {
      authTagLength: 16,
    });
    decipher.setAAD(Buffer.from(associatedData));
    decipher.setAuthTag(envelope.subarray(offset + 12, offset + 28));
    return Buffer.concat([decipher.update(envelope.subarray(offset + 28)), decipher.final()]);
  }
}

export const FIELD_CIPHER = Symbol('FIELD_CIPHER');
