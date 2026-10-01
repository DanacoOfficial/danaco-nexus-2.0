import tokensCss from '@nexus/tokens/css/tokens.css?inline';
import { defineNexusElements } from '../src/index.ts';

defineNexusElements();
if (!document.getElementById('nexus-tokens')) {
  const style = document.createElement('style');
  style.id = 'nexus-tokens';
  style.textContent = tokensCss;
  document.head.append(style);
}

export async function mount<T extends HTMLElement>(markup: string): Promise<T> {
  const host = document.createElement('div');
  host.innerHTML = markup;
  document.body.append(host);
  const element = host.firstElementChild as T & { updateComplete?: Promise<unknown> };
  await element.updateComplete;
  return element;
}

export function cleanup(): void {
  document.body.replaceChildren();
}

export function shadow<T extends Element>(host: Element, selector: string): T {
  const found = host.shadowRoot?.querySelector<T>(selector);
  if (!found) throw new Error(`Brak ${selector} w shadow DOM`);
  return found;
}
