import type { ReactNode } from 'react';
import { flag, initials } from './shared.ts';

export function Card({
  heading,
  interactive,
  children,
}: {
  heading?: string;
  interactive?: boolean;
  children?: ReactNode;
}) {
  return (
    <section className="nx-card nx-control" data-interactive={flag(interactive)}>
      {heading ? <h3 className="nx-card__title">{heading}</h3> : null}
      <div className="nx-card__body">{children}</div>
    </section>
  );
}

export function Spinner({ label = 'Ładowanie' }: { label?: string }) {
  return <span className="nx-spinner nx-control" role="status" aria-label={label} />;
}

/** Pasek postępu; bez `value` — stan nieokreślony (brak aria-valuenow). */
export function Progress({
  value,
  max = 100,
  label,
}: {
  value?: number;
  max?: number;
  label: string;
}) {
  const ratio = value === undefined ? 1 : Math.min(Math.max(value / max, 0), 1);
  return (
    <div
      className="nx-progress nx-control"
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={max}
      aria-valuenow={value}
    >
      <div className="nx-progress__bar" style={{ transform: `scaleX(${ratio})` }} />
    </div>
  );
}

export function EmptyState({
  heading,
  description,
  icon,
  actions,
}: {
  heading: string;
  description?: string;
  icon?: ReactNode;
  actions?: ReactNode;
}) {
  return (
    <div className="nx-empty-state nx-control">
      {icon}
      <h2 className="nx-empty-state__title">{heading}</h2>
      {description ? <p className="nx-empty-state__description">{description}</p> : null}
      {actions}
    </div>
  );
}

export type BadgeTone = 'accent' | 'success' | 'warning' | 'danger';

export function Badge({ tone = 'accent', children }: { tone?: BadgeTone; children: ReactNode }) {
  return (
    <span className="nx-badge nx-control" data-tone={tone}>
      {children}
    </span>
  );
}

export function Avatar({
  name,
  src,
  size = 'medium',
}: {
  name: string;
  src?: string;
  size?: 'medium' | 'large';
}) {
  return (
    <span className="nx-avatar nx-control" data-size={size} role="img" aria-label={name}>
      {src ? <img src={src} alt="" /> : initials(name)}
    </span>
  );
}
