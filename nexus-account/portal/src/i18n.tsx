import { createContext, useContext, useMemo, useState, type ReactNode } from 'react';
import { en } from './messages/en.ts';
import { pl, type Messages } from './messages/pl.ts';

export type Locale = 'pl' | 'en';
const CATALOGS: Record<Locale, Messages> = { pl, en };

interface I18n {
  readonly locale: Locale;
  readonly t: Messages;
  setLocale(locale: Locale): void;
}

const I18nContext = createContext<I18n | null>(null);

export function detectLocale(languages: readonly string[] = navigator.languages): Locale {
  return languages.some((language) => language.toLowerCase().startsWith('pl')) ? 'pl' : 'en';
}

export function I18nProvider({ initial, children }: { initial?: Locale; children: ReactNode }) {
  const [locale, setLocale] = useState<Locale>(initial ?? detectLocale());
  const value = useMemo(() => ({ locale, t: CATALOGS[locale], setLocale }), [locale]);
  return (
    <I18nContext.Provider value={value}>
      <div lang={locale}>{children}</div>
    </I18nContext.Provider>
  );
}

export function useI18n(): I18n {
  const context = useContext(I18nContext);
  if (context === null) throw new Error('useI18n wymaga I18nProvider');
  return context;
}

/** Komunikat błędu API po kodzie Problem Details; nieznany kod — komunikat ogólny. */
export function errorMessage(t: Messages, code: string): string {
  return (t.errors as Record<string, string>)[code] ?? t.errors.unexpected_error;
}
