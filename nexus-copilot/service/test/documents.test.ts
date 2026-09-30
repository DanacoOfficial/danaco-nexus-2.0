import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { readFile } from 'node:fs/promises';
import { randomUUID } from 'node:crypto';
import { startTestApp, type TestApp } from './app.js';
import { DOCUMENT_TYPES, htmlToText } from '../src/documents/documents.service.js';
import { FieldCipher } from '../src/common/crypto.js';
import { ChatService, buildUserContent } from '../src/chat/chat.service.js';
import { PlansService } from '../src/plans/plans.service.js';
import { loadConfig, ConfigError } from '../src/config/config.js';
import { ModelGateway } from '../src/gateway/model-gateway.js';
import { ProviderKeysService } from '../src/keys/provider-keys.service.js';
import { UsageService } from '../src/usage/usage.service.js';

let test: TestApp;
let token: string;

beforeAll(async () => {
  test = await startTestApp();
  token = await test.account.token(randomUUID(), { scope: 'assistant' });
});
afterAll(() => test.close());

const extract = (raw: Buffer, contentType: string) =>
  test.request('POST', '/v1/assistant/documents', { token, raw, contentType });

describe('dokumenty', () => {
  it('PDF, DOCX, tekst, Markdown i HTML', async () => {
    const pdf = await extract(
      await readFile(new URL('./fixtures/faktura.pdf', import.meta.url)),
      DOCUMENT_TYPES.pdf,
    );
    expect(pdf.statusCode).toBe(200);
    expect(pdf.json()).toMatchObject({ pages: 1, truncated: false });
    expect(pdf.json<{ text: string }>().text).toContain('Faktura numer 2026');

    const docx = await extract(
      await readFile(new URL('./fixtures/umowa.docx', import.meta.url)),
      DOCUMENT_TYPES.docx,
    );
    expect(docx.json<{ text: string }>().text).toBe(
      'Umowa o świadczenie usług\n\nStrony zgodnie ustalają warunki współpracy.',
    );

    const text = await extract(
      Buffer.from('Linia 1\r\nLinia 2   \n\n\n\nLinia 3'),
      'text/plain; charset=utf-8',
    );
    expect(text.json()).toMatchObject({ text: 'Linia 1\nLinia 2\n\nLinia 3', pages: null });
    const markdown = await extract(Buffer.from('# Nagłówek'), DOCUMENT_TYPES.markdown);
    expect(markdown.json()).toMatchObject({ text: '# Nagłówek' });
    const html = await extract(
      Buffer.from('<html><script>alert(1)</script><p>Akapit &amp; więcej</p><br>Dalej</html>'),
      DOCUMENT_TYPES.html,
    );
    expect(html.json<{ text: string }>().text).toBe('Akapit & więcej\n\nDalej');
  });

  it('limity i dokumenty nieczytelne', async () => {
    const long = await extract(Buffer.from('a'.repeat(6000)), 'text/plain');
    expect(long.json()).toMatchObject({ chars: 6000, truncated: true });
    expect(long.json<{ text: string }>().text).toHaveLength(5000);
    expect((await extract(Buffer.alloc(70 * 1024, 97), 'text/plain')).statusCode).toBe(413);
    const empty = await test.request('POST', '/v1/assistant/documents', { token });
    expect(empty.json()).toMatchObject({ code: 'document_too_large' });
    for (const [body, type] of [
      [Buffer.from('%PDF-1.4 uszkodzony'), DOCUMENT_TYPES.pdf],
      [Buffer.from('nie-zip'), DOCUMENT_TYPES.docx],
      [Buffer.from([0xff, 0xfe, 0xfd]), 'text/plain'],
      [Buffer.from('   \n\n  '), 'text/plain'],
    ] as const) {
      const response = await extract(body, type);
      expect(response.json()).toMatchObject({ code: 'document_unreadable' });
    }
    expect((await extract(Buffer.from('x'), 'application/zip')).statusCode).toBe(415);
  });

  it('encje HTML i znaczniki blokowe', () => {
    expect(
      htmlToText('<div>a&lt;b&gt;&quot;c&quot;&#39;d&#39;&nbsp;e</div><style>x{}</style>'),
    ).toBe(' a<b>"c"\'d\' e\n ');
  });
});

describe('brama modeli', () => {
  it('dostawca bez adresu jest niedostępny', async () => {
    const gateway = new ModelGateway(
      { ...test.config, OLLAMA_BASE_URL: undefined },
      test.app.get(ProviderKeysService),
      test.app.get(UsageService),
    );
    await expect(
      gateway.preflight(
        { userId: randomUUID(), plan: 'plus' },
        { provider: 'ollama', model: 'llama4' },
      ),
    ).rejects.toMatchObject({ code: 'provider_unavailable' });
  });
});

describe('szyfrowanie kluczy', () => {
  it('rotacja: stary klucz deszyfruje, zły kontekst i nieznany klucz są odrzucane', () => {
    const oldKey = { id: 'old', key: Buffer.alloc(32, 1) };
    const newKey = { id: 'new', key: Buffer.alloc(32, 2) };
    const envelope = new FieldCipher([oldKey]).encrypt(Buffer.from('sk-tajny'), 'ctx');
    const rotated = new FieldCipher([newKey, oldKey]);
    expect(rotated.decrypt(envelope, 'ctx').toString()).toBe('sk-tajny');
    expect(() => rotated.decrypt(envelope, 'inny')).toThrow();
    expect(() => new FieldCipher([newKey]).decrypt(envelope, 'ctx')).toThrow(/klucz/);
    const broken = Buffer.from(envelope);
    broken[0] = 9;
    expect(() => rotated.decrypt(broken, 'ctx')).toThrow(/koperta/);
  });
});

describe('konfiguracja i usługi pomocnicze', () => {
  it('walidacja kluczy szyfrowania i modeli', () => {
    const base = {
      NEXUS_REGION: 'eu',
      PUBLIC_URL: 'https://a.test',
      DATABASE_URL: 'postgres://a@b/c',
      ACCOUNT_ISSUER: 'https://a.test',
      ACCOUNT_JWKS_URL: 'https://a.test/j',
      ACCOUNT_INTERNAL_URL: 'https://a.test',
      ASSISTANT_DEFAULT_MODEL: 'openai:gpt-5.1',
    };
    expect(() => loadConfig({ ...base, NEXUS_DATA_ENCRYPTION_KEYS: 'ZŁY:abc' })).toThrow(
      ConfigError,
    );
    expect(() => loadConfig({ ...base, NEXUS_DATA_ENCRYPTION_KEYS: 'bez-dwukropka' })).toThrow(
      ConfigError,
    );
    const config = loadConfig({
      ...base,
      NEXUS_DATA_ENCRYPTION_KEYS: `a:${Buffer.alloc(32).toString('base64')}, b:${Buffer.alloc(32, 1).toString('base64')}`,
      ASSISTANT_FALLBACK_MODELS: ' gemini:x , ',
    });
    expect(config.NEXUS_DATA_ENCRYPTION_KEYS.map((key) => key.id)).toEqual(['a', 'b']);
    expect(config.ASSISTANT_FALLBACK_MODELS).toEqual(['gemini:x']);
    expect(() =>
      loadConfig({
        ...base,
        NEXUS_DATA_ENCRYPTION_KEYS: `a:${Buffer.alloc(32).toString('base64')}`,
        ASSISTANT_DEFAULT_MODEL: 'gpt',
      }),
    ).toThrow(ConfigError);
  });

  it('treść wiadomości bez zadania i kontekstu', () => {
    expect(buildUserContent({ content: 'Pytanie', task: 'chat' })).toBe('Pytanie');
  });

  it('usuwa trwale rozmowy po okresie karencji', async () => {
    const chat = test.app.get(ChatService);
    const userId = randomUUID();
    const created = await chat.create(userId, {});
    await chat.remove(userId, created.id);
    expect(await chat.purgeDeleted(30)).toBe(0);
    expect(
      await chat.purgeDeleted(30, new Date(Date.now() + 31 * 86_400_000)),
    ).toBeGreaterThanOrEqual(1);
  });

  it('limity planów: pamięć podręczna przy awarii Account, 503 bez danych, nieznany plan', async () => {
    const plans = test.app.get(PlansService);
    await expect(plans.limits('nieznany')).resolves.toMatchObject({ assistantMonthlyTokens: 50 });
    test.account.plansStatus = 500;
    (plans as unknown as { cache: { fetchedAt: number } }).cache.fetchedAt = 0;
    await expect(plans.limits('plus')).resolves.toMatchObject({
      assistantMonthlyTokens: 1_000_000,
    });
    await expect(new PlansService(test.config).limits('free')).rejects.toMatchObject({
      code: 'plans_unavailable',
    });
    test.account.plansStatus = 200;
  });
});
