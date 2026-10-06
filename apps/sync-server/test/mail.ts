import { inject, vi } from 'vitest';

interface MailpitMessage {
  ID: string;
  To: { Address: string }[];
  Subject: string;
}

/** Ostatnia wiadomość do adresu (Mailpit API) — czeka, aż dotrze. */
export async function lastMailTo(address: string): Promise<{ subject: string; text: string }> {
  const api = inject('mailpitApi');
  return vi.waitFor(
    async () => {
      const search = await fetch(
        `${api}/search?query=${encodeURIComponent(`to:"${address}"`)}&limit=1`,
      );
      const { messages } = (await search.json()) as { messages: MailpitMessage[] };
      const [latest] = messages;
      if (latest === undefined) throw new Error(`Brak wiadomości do ${address}`);
      const detail = (await (await fetch(`${api}/message/${latest.ID}`)).json()) as {
        Subject: string;
        Text: string;
      };
      return { subject: detail.Subject, text: detail.Text };
    },
    { timeout: 10_000, interval: 200 },
  );
}

export async function mailCount(address: string): Promise<number> {
  const search = await fetch(
    `${inject('mailpitApi')}/search?query=${encodeURIComponent(`to:"${address}"`)}`,
  );
  return ((await search.json()) as { messages_count: number }).messages_count;
}

export function tokenFromLink(text: string): string {
  const match = /#token=([\w-]+)/.exec(text);
  if (!match?.[1]) throw new Error('Wiadomość nie zawiera linku z tokenem');
  return match[1];
}
