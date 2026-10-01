import { afterEach, describe, expect, it, vi } from 'vitest';
import { userEvent } from 'vitest/browser';
import { cleanup, mount, shadow } from './setup.ts';
import type { NxButton, NxCheckbox, NxSwitch, NxTextField, NxCard } from '../src/index.ts';
import { defineNexusElements, elementDefinitions } from '../src/index.ts';

afterEach(cleanup);

describe('rejestracja', () => {
  it('definiuje wszystkie elementy i jest idempotentna', () => {
    defineNexusElements();
    for (const name of Object.keys(elementDefinitions)) {
      expect(customElements.get(name)).toBeDefined();
    }
  });
});

describe('nx-button', () => {
  it('renderuje wariant, rozmiar i etykietę dostępności', async () => {
    const button = await mount<NxButton>(
      '<nx-button variant="primary" size="large" icon-only label="Szukaj">x</nx-button>',
    );
    const inner = shadow<HTMLButtonElement>(button, 'button');
    expect(inner.dataset.variant).toBe('primary');
    expect(inner.dataset.size).toBe('large');
    expect(inner.hasAttribute('data-icon-only')).toBe(true);
    expect(inner.getAttribute('aria-label')).toBe('Szukaj');
  });

  it('używa kolorów tokenów motywu', async () => {
    const button = await mount<NxButton>('<nx-button variant="primary">OK</nx-button>');
    const inner = shadow<HTMLButtonElement>(button, 'button');
    expect(getComputedStyle(inner).backgroundColor).toBe('rgb(79, 63, 224)');
    document.documentElement.dataset.theme = 'dark';
    expect(getComputedStyle(inner).backgroundColor).toBe('rgb(154, 143, 255)');
    delete document.documentElement.dataset.theme;
  });

  it('wysyła i resetuje formularz zgodnie z type', async () => {
    const form = await mount<HTMLFormElement>(
      '<form><nx-button type="submit">Wyślij</nx-button><nx-button type="reset">Wyczyść</nx-button><nx-button>Nic</nx-button></form>',
    );
    const [submit, reset, plain] = [...form.querySelectorAll('nx-button')] as NxButton[];
    await Promise.all([submit, reset, plain].map((element) => element?.updateComplete));
    const onSubmit = vi.fn((event: Event) => event.preventDefault());
    const onReset = vi.fn();
    form.addEventListener('submit', onSubmit);
    form.addEventListener('reset', onReset);
    shadow<HTMLButtonElement>(submit as NxButton, 'button').click();
    shadow<HTMLButtonElement>(reset as NxButton, 'button').click();
    shadow<HTMLButtonElement>(plain as NxButton, 'button').click();
    expect(onSubmit).toHaveBeenCalledTimes(1);
    expect(onReset).toHaveBeenCalledTimes(1);
  });

  it('nie wysyła formularza, gdy jest wyłączony, i działa poza formularzem', async () => {
    const form = await mount<HTMLFormElement>(
      '<form><nx-button type="submit" disabled>Wyślij</nx-button></form>',
    );
    const button = form.querySelector('nx-button') as NxButton;
    await button.updateComplete;
    const onSubmit = vi.fn((event: Event) => event.preventDefault());
    form.addEventListener('submit', onSubmit);
    button.disabled = false;
    await button.updateComplete;
    button.disabled = true;
    await button.updateComplete;
    shadow<HTMLButtonElement>(button, 'button').dispatchEvent(new MouseEvent('click'));
    expect(onSubmit).not.toHaveBeenCalled();
    const lone = await mount<NxButton>('<nx-button type="submit">Sam</nx-button>');
    shadow<HTMLButtonElement>(lone, 'button').click();
  });
});

describe('nx-text-field', () => {
  it('wiąże etykietę, podpowiedź i błąd z polem', async () => {
    const field = await mount<NxTextField>(
      '<nx-text-field label="E-mail" hint="Służbowy" error="Niepoprawny adres" type="email" name="email" placeholder="a@b.pl" autocomplete="email"></nx-text-field>',
    );
    const input = shadow<HTMLInputElement>(field, 'input');
    const label = shadow<HTMLLabelElement>(field, 'label');
    expect(label.htmlFor).toBe(input.id);
    expect(input.getAttribute('aria-invalid')).toBe('true');
    expect(input.getAttribute('aria-describedby')).toBe(`${input.id}-hint ${input.id}-error`);
    expect(shadow(field, '[role="alert"]').textContent).toBe('Niepoprawny adres');
  });

  it('przekazuje wartość do formularza i zgłasza brak wymaganej wartości', async () => {
    const form = await mount<HTMLFormElement>(
      '<form><nx-text-field label="Nazwa" name="nazwa" required></nx-text-field></form>',
    );
    const field = form.querySelector('nx-text-field') as NxTextField;
    await field.updateComplete;
    expect(form.checkValidity()).toBe(false);
    const input = shadow<HTMLInputElement>(field, 'input');
    const onInput = vi.fn();
    field.addEventListener('input', onInput);
    await userEvent.type(input, 'Anna');
    await field.updateComplete;
    expect(field.value).toBe('Anna');
    expect(onInput).toHaveBeenCalled();
    expect(new FormData(form).get('nazwa')).toBe('Anna');
    expect(form.checkValidity()).toBe(true);
    expect(input.hasAttribute('aria-describedby')).toBe(false);
  });
});

describe('nx-switch i nx-checkbox', () => {
  it.each(['nx-switch', 'nx-checkbox'])(
    '%s przełącza stan kliknięciem i klawiaturą',
    async (tag) => {
      const element = await mount<NxSwitch | NxCheckbox>(
        `<${tag} label="Synchronizacja"></${tag}>`,
      );
      const button = shadow<HTMLButtonElement>(element, 'button');
      const onChange = vi.fn();
      element.addEventListener('change', onChange);
      await userEvent.click(button);
      await element.updateComplete;
      expect(element.checked).toBe(true);
      expect(button.getAttribute('aria-checked')).toBe('true');
      button.focus();
      await userEvent.keyboard(' ');
      await element.updateComplete;
      expect(element.checked).toBe(false);
      expect(onChange).toHaveBeenCalledTimes(2);
    },
  );

  it.each(['nx-switch', 'nx-checkbox'])('%s nie zmienia stanu, gdy jest wyłączony', async (tag) => {
    const element = await mount<NxSwitch | NxCheckbox>(`<${tag} label="X" disabled></${tag}>`);
    shadow<HTMLButtonElement>(element, 'button').click();
    await element.updateComplete;
    expect(element.checked).toBe(false);
    expect(shadow(element, 'button').getAttribute('aria-disabled')).toBe('true');
  });
});

describe('nx-card', () => {
  it('renderuje nagłówek tylko gdy podany', async () => {
    const card = await mount<NxCard>('<nx-card heading="Kolekcja" interactive>Treść</nx-card>');
    expect(shadow(card, 'h3').textContent).toBe('Kolekcja');
    expect(shadow(card, 'section').hasAttribute('data-interactive')).toBe(true);
    const plain = await mount<NxCard>('<nx-card>Treść</nx-card>');
    expect(plain.shadowRoot?.querySelector('h3')).toBeNull();
  });
});
