import { describe, expect, it, vi } from 'vitest';
import { render } from 'vitest-browser-react';
import { userEvent } from 'vitest/browser';
import { useState } from 'react';
import {
  Avatar,
  Badge,
  Button,
  Card,
  Checkbox,
  EmptyState,
  Progress,
  Spinner,
  Switch,
  TextField,
} from '../src/index.ts';
import { initials, moveIndex } from '../src/shared.ts';

describe('Button', () => {
  it('renderuje markup wspólny z nx-button i kolory tokenów', async () => {
    const screen = await render(
      <Button variant="primary" size="large" iconOnly label="Szukaj">
        x
      </Button>,
    );
    const button = screen.container.querySelector('button') as HTMLButtonElement;
    expect(button.className).toBe('nx-button nx-control');
    expect(button.dataset.variant).toBe('primary');
    expect(button.dataset.size).toBe('large');
    expect(button.getAttribute('data-icon-only')).toBe('');
    expect(button.getAttribute('aria-label')).toBe('Szukaj');
    expect(button.type).toBe('button');
    expect(getComputedStyle(button).backgroundColor).toBe('rgb(79, 63, 224)');
  });

  it('domyślnie ma wariant secondary, rozmiar medium i przekazuje atrybuty', async () => {
    const onClick = vi.fn();
    const screen = await render(
      <Button type="submit" onClick={onClick}>
        Wyślij
      </Button>,
    );
    const button = screen.container.querySelector('button') as HTMLButtonElement;
    expect(button.dataset.variant).toBe('secondary');
    expect(button.dataset.size).toBe('medium');
    expect(button.hasAttribute('data-icon-only')).toBe(false);
    await userEvent.click(button);
    expect(onClick).toHaveBeenCalled();
  });
});

describe('TextField', () => {
  it('wiąże etykietę, podpowiedź i błąd', async () => {
    const screen = await render(
      <TextField label="E-mail" hint="Służbowy" error="Zły adres" type="email" />,
    );
    const input = screen.container.querySelector('input') as HTMLInputElement;
    expect((screen.container.querySelector('label') as HTMLLabelElement).htmlFor).toBe(input.id);
    expect(input.getAttribute('aria-describedby')).toBe(`${input.id}-hint ${input.id}-error`);
    expect(input.getAttribute('aria-invalid')).toBe('true');
    expect(screen.container.querySelector('[role="alert"]')?.textContent).toBe('Zły adres');
  });

  it('bez podpowiedzi i błędu nie ustawia aria-describedby', async () => {
    const screen = await render(<TextField label="Nazwa" defaultValue="Anna" />);
    const input = screen.container.querySelector('input') as HTMLInputElement;
    expect(input.hasAttribute('aria-describedby')).toBe(false);
    expect(input.getAttribute('aria-invalid')).toBe('false');
    expect(input.type).toBe('text');
  });
});

function Controlled({ kind, disabled }: { kind: 'switch' | 'checkbox'; disabled?: boolean }) {
  const [checked, setChecked] = useState(false);
  const Toggle = kind === 'switch' ? Switch : Checkbox;
  return (
    <Toggle
      checked={checked}
      onChange={setChecked}
      label="Synchronizacja"
      disabled={disabled ?? false}
    />
  );
}

describe('Switch i Checkbox', () => {
  it.each(['switch', 'checkbox'] as const)('%s przełącza kliknięciem i Spacją', async (kind) => {
    const screen = await render(<Controlled kind={kind} />);
    const button = screen.container.querySelector('button') as HTMLButtonElement;
    expect(button.getAttribute('role')).toBe(kind);
    await userEvent.click(button);
    expect(button.getAttribute('aria-checked')).toBe('true');
    button.focus();
    await userEvent.keyboard(' ');
    expect(button.getAttribute('aria-checked')).toBe('false');
  });

  it.each(['switch', 'checkbox'] as const)('%s wyłączony nie zmienia stanu', async (kind) => {
    const screen = await render(<Controlled kind={kind} disabled />);
    const button = screen.container.querySelector('button') as HTMLButtonElement;
    button.click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(button.getAttribute('aria-checked')).toBe('false');
    expect(button.getAttribute('aria-disabled')).toBe('true');
  });
});

describe('elementy prezentacji', () => {
  it('Card pokazuje nagłówek i flagę interakcji tylko gdy podane', async () => {
    const screen = await render(
      <>
        <Card heading="Kolekcja" interactive>
          Treść
        </Card>
        <Card>Bez nagłówka</Card>
      </>,
    );
    const [first, second] = [...screen.container.querySelectorAll('section')];
    expect(first?.querySelector('h3')?.textContent).toBe('Kolekcja');
    expect(first?.getAttribute('data-interactive')).toBe('');
    expect(second?.querySelector('h3')).toBeNull();
    expect(second?.hasAttribute('data-interactive')).toBe(false);
  });

  it('Progress ogranicza wartość i obsługuje stan nieokreślony', async () => {
    const screen = await render(
      <>
        <Progress label="A" value={150} />
        <Progress label="B" value={-3} max={10} />
        <Progress label="C" value={5} max={10} />
        <Progress label="D" />
      </>,
    );
    const bars = [...screen.container.querySelectorAll<HTMLElement>('.nx-progress__bar')].map(
      (bar) => bar.style.transform,
    );
    expect(bars).toEqual(['scaleX(1)', 'scaleX(0)', 'scaleX(0.5)', 'scaleX(1)']);
    expect(screen.container.querySelectorAll('[aria-valuenow]').length).toBe(3);
  });

  it('Spinner, EmptyState, Badge, Avatar', async () => {
    const screen = await render(
      <>
        <Spinner />
        <EmptyState heading="Pusto" description="Dodaj coś" actions={<Button>Dodaj</Button>} />
        <EmptyState heading="Bez opisu" />
        <Badge tone="success">Nowe</Badge>
        <Badge>3</Badge>
        <Avatar name="Jan Nowak" size="large" />
        <Avatar name="Ola" src="data:image/gif;base64,R0lGODlhAQABAAAAACw=" />
      </>,
    );
    expect(screen.container.querySelector('.nx-spinner')?.getAttribute('aria-label')).toBe(
      'Ładowanie',
    );
    expect(screen.container.querySelectorAll('.nx-empty-state__description').length).toBe(1);
    expect(
      [...screen.container.querySelectorAll('.nx-badge')].map((badge) =>
        badge.getAttribute('data-tone'),
      ),
    ).toEqual(['success', 'accent']);
    const avatars = screen.container.querySelectorAll('.nx-avatar');
    expect(avatars[0]?.textContent).toBe('JN');
    expect(avatars[1]?.querySelector('img')?.getAttribute('alt')).toBe('');
  });

  it('funkcje pomocnicze', () => {
    expect(initials('Anna Maria Kowalska')).toBe('AK');
    expect(initials('')).toBe('');
    expect(moveIndex(0, 'ArrowUp', 2)).toBe(1);
    expect(moveIndex(0, 'ArrowRight', 2)).toBe(1);
    expect(moveIndex(1, 'Home', 2)).toBe(0);
    expect(moveIndex(0, 'End', 2)).toBe(1);
    expect(moveIndex(0, 'x', 2)).toBeUndefined();
  });
});
