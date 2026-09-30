import { Button, Card, Dialog, Spinner, TextField } from '@nexus/react';
import { useEffect, useState, type ReactNode } from 'react';
import symbolUrl from '@nexus/brand/src/logo/final/symbol.svg?url';
import { errorMessage, useI18n } from './i18n.tsx';
import type { Resource } from './hooks.ts';

/** Układ ekranów bez zalogowania: znak marki, tytuł i jedna karta z formularzem. */
export function AuthLayout({ title, children }: { title: string; children: ReactNode }) {
  const { t } = useI18n();
  return (
    <main
      id="content"
      className="mx-auto flex min-h-dvh w-full max-w-md flex-col justify-center gap-6 px-4 py-10"
    >
      <div className="flex items-center gap-3">
        <img src={symbolUrl} alt="" width={40} height={40} />
        <span className="text-lg font-semibold">{t.common.appName}</span>
      </div>
      <h1 className="text-2xl font-semibold">{title}</h1>
      <Card>{children}</Card>
    </main>
  );
}

export function FormError({ code }: { code: string | undefined }) {
  const { t } = useI18n();
  if (code === undefined) return null;
  return (
    <p role="alert" className="nx-text-danger text-sm">
      {errorMessage(t, code)}
    </p>
  );
}

/** Stany widoku danych: ładowanie, błąd z ponowieniem, treść. */
export function ResourceView<T>({
  resource,
  reload,
  children,
}: {
  resource: Resource<T>;
  reload: () => void;
  children: (data: T) => ReactNode;
}) {
  const { t } = useI18n();
  if (resource.state === 'loading') {
    return (
      <div className="flex justify-center py-8">
        <Spinner label={t.common.loading} />
      </div>
    );
  }
  if (resource.state === 'error') {
    return (
      <div role="alert" className="flex flex-col items-start gap-3 py-4">
        <p>
          {t.common.loadFailed}: {errorMessage(t, resource.code)}
        </p>
        <Button onClick={reload}>{t.common.retry}</Button>
      </div>
    );
  }
  return <>{children(resource.data)}</>;
}

/** Dialog z jednym polem tekstowym (zmiana nazwy urządzenia lub klucza). */
export function RenameDialog({
  open,
  heading,
  label,
  initial,
  onCancel,
  onSave,
}: {
  open: boolean;
  heading: string;
  label: string;
  initial: string;
  onCancel: () => void;
  onSave: (value: string) => void;
}) {
  const { t } = useI18n();
  const [value, setValue] = useState(initial);
  useEffect(() => setValue(initial), [initial, open]);
  return (
    <Dialog
      heading={heading}
      open={open}
      onClose={onCancel}
      actions={
        <>
          <Button onClick={onCancel}>{t.common.cancel}</Button>
          <Button
            variant="primary"
            disabled={value.trim() === ''}
            onClick={() => onSave(value.trim())}
          >
            {t.common.save}
          </Button>
        </>
      }
    >
      <TextField label={label} value={value} onChange={(event) => setValue(event.target.value)} />
    </Dialog>
  );
}

export function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-4" aria-labelledby={`section-${title}`}>
      <h2 id={`section-${title}`} className="text-lg font-semibold">
        {title}
      </h2>
      {children}
    </section>
  );
}

export function formatDate(value: string, locale: string): string {
  return new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeStyle: 'short' }).format(
    new Date(value),
  );
}

export function formatBytes(bytes: number, locale: string): string {
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let value = bytes;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  return `${new Intl.NumberFormat(locale, { maximumFractionDigits: 1 }).format(value)} ${units[unit]}`;
}
