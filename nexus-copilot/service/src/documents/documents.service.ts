import { Inject, Injectable } from '@nestjs/common';
import { extractText, getDocumentProxy } from 'unpdf';
import mammoth from 'mammoth';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DomainError } from '../common/problem.js';

export const DOCUMENT_TYPES = {
  pdf: 'application/pdf',
  docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  text: 'text/plain',
  markdown: 'text/markdown',
  html: 'text/html',
} as const;

const unreadable = () =>
  new DomainError(
    'document_unreadable',
    422,
    'Unprocessable Content',
    'Nie udało się odczytać tekstu dokumentu',
  );

/**
 * Wyodrębnienie tekstu z dokumentu do analizy przez asystenta. Dokument nie jest przechowywany — tekst wraca do
 * klienta, który dołącza go do wiadomości jako kontekst (jawna decyzja użytkownika, AS-3).
 */
@Injectable()
export class DocumentsService {
  constructor(@Inject(APP_CONFIG) private readonly config: AppConfig) {}

  async extract(body: Buffer, contentType: string) {
    if (body.length === 0 || body.length > this.config.DOCUMENT_MAX_BYTES) {
      throw new DomainError(
        'document_too_large',
        413,
        'Payload Too Large',
        'Dokument jest pusty albo za duży',
        {
          limit: this.config.DOCUMENT_MAX_BYTES,
        },
      );
    }
    const type = contentType.split(';')[0]?.trim().toLowerCase();
    let text: string;
    let pages: number | null = null;
    try {
      if (type === DOCUMENT_TYPES.pdf) {
        const pdf = await getDocumentProxy(new Uint8Array(body));
        const result = await extractText(pdf, { mergePages: true });
        text = result.text;
        pages = result.totalPages;
      } else if (type === DOCUMENT_TYPES.docx) {
        text = (await mammoth.extractRawText({ buffer: body })).value;
      } else if (type === DOCUMENT_TYPES.html) {
        text = htmlToText(body.toString('utf8'));
      } else {
        text = new TextDecoder('utf-8', { fatal: true }).decode(body);
      }
    } catch {
      throw unreadable();
    }
    const normalized = text
      .replace(/\r\n/g, '\n')
      .replace(/[ \t]+\n/g, '\n')
      .replace(/\n{3,}/g, '\n\n')
      .trim();
    if (normalized === '') throw unreadable();
    const truncated = normalized.length > this.config.DOCUMENT_MAX_CHARS;
    return {
      text: truncated ? normalized.slice(0, this.config.DOCUMENT_MAX_CHARS) : normalized,
      chars: normalized.length,
      truncated,
      pages,
    };
  }
}

/** Tekst dokumentu HTML bez skryptów, stylów i znaczników (encje podstawowe zamienione na znaki). */
export function htmlToText(html: string): string {
  return html
    .replace(/<(script|style|noscript)[^>]*>[\s\S]*?<\/\1>/gi, ' ')
    .replace(/<br\s*\/?>|<\/(p|div|li|h[1-6]|tr)>/gi, '\n')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;/g, ' ')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&amp;/g, '&')
    .replace(/[ \t]{2,}/g, ' ');
}
