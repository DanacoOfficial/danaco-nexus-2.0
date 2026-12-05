// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/menu.ts
// Responsibility:   Implements menu.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type PropertyValues, type TemplateResult } from "lit";
import { type Shortcut } from "@nexus/design-styles";
import { defineElement, nextId, NxElement } from "../base/nx-element.ts";
import {
  ariaTrue,
  flag,
  kbd,
  renderIcon,
  shortcutConverter,
  type IconValue,
} from "../base/template.ts";

export interface MenuItemData {
  id: string;
  label: string;
  description?: string;
  icon?: IconValue;
  shortcut?: Shortcut;
  destructive?: boolean;
  disabled?: boolean;
  /** Pole zaznacza pozycję wyboru w roli `menuitemradio` z `aria-checked`. */
  checked?: boolean;
  onSelect?: () => void;
}

export type MenuEntry =
  | MenuItemData
  | { type: "separator" }
  | { type: "group"; label: string; items: readonly MenuItemData[] };

function isItem(entry: MenuEntry): entry is MenuItemData {
  return !("type" in entry);
}

/** Pozycje, do których można przejść klawiaturą, w kolejności wyświetlania. */
function enabledItems(entries: readonly MenuEntry[]): MenuItemData[] {
  const flat = entries.flatMap((entry) =>
    isItem(entry) ? [entry] : entry.type === "group" ? entry.items : [],
  );
  return flat.filter((item) => !item.disabled);
}

/** Pozycja menu zapisana w znaczniku: `<nx-menu-item id="…" label="…">`; dane czyta `nx-menu`. */
export class NxMenuItem extends NxElement {
  static override properties = {
    itemId: { type: String, attribute: "item-id" },
    label: { type: String },
    description: { type: String },
    icon: {},
    shortcut: { converter: shortcutConverter },
    destructive: { type: Boolean },
    disabled: { type: Boolean },
    checked: { type: Boolean },
    checkable: { type: Boolean },
  };

  declare itemId: string;
  declare label: string;
  declare description: string;
  declare icon: IconValue;
  declare shortcut: Shortcut | undefined;
  declare destructive: boolean;
  declare disabled: boolean;
  declare checked: boolean;
  declare checkable: boolean;

  constructor() {
    super();
    this.itemId = "";
    this.label = "";
    this.description = "";
    this.destructive = false;
    this.disabled = false;
    this.checked = false;
    this.checkable = false;
  }

  data(): MenuItemData {
    return {
      id: this.itemId || this.label,
      label: this.label,
      ...(this.description ? { description: this.description } : {}),
      ...(this.icon ? { icon: this.icon } : {}),
      ...(this.shortcut ? { shortcut: this.shortcut } : {}),
      destructive: this.destructive,
      disabled: this.disabled,
      ...(this.checkable ? { checked: this.checked } : {}),
    };
  }

  protected override updated(): void {
    const menu = this.closest("nx-menu");
    if (menu instanceof NxMenu) menu.requestUpdate();
  }

  override render(): TemplateResult {
    return html``;
  }
}

/**
 * Menu rozwijane: role `menu` i `menuitem`, fokus na pozycjach (strzałki, Home, End, litera),
 * Esc wraca na wyzwalacz, Tab zamyka menu. Wyzwalacz w gnieździe `trigger`, pozycje z `items`
 * albo z elementów `nx-menu-item`; wybór zgłasza `nx-select` z `id` pozycji.
 */
export class NxMenu extends NxElement {
  static override properties = {
    items: { attribute: false },
    align: { type: String },
    side: { type: String },
    label: { type: String },
    open: { state: true },
    active: { state: true },
  };

  declare items: readonly MenuEntry[];
  declare align: "start" | "end";
  declare side: "top" | "bottom";
  declare label: string;
  declare open: boolean;
  declare active: number;
  readonly #id = nextId("nx-menu");
  readonly #onPointerDown = (event: MouseEvent): void => {
    if (event.target instanceof Node && !this.contains(event.target)) this.open = false;
  };

  constructor() {
    super();
    this.items = [];
    this.align = "start";
    this.side = "bottom";
    this.label = "Menu";
    this.open = false;
    this.active = 0;
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    document.removeEventListener("mousedown", this.#onPointerDown);
  }

  #entries(): readonly MenuEntry[] {
    const declared = this.slotted().filter(
      (node): node is NxMenuItem => node instanceof NxMenuItem,
    );
    return declared.length > 0 ? declared.map((item) => item.data()) : this.items;
  }

  #triggerButton(): HTMLElement | null {
    const node = this.slotted("trigger").find(
      (item): item is HTMLElement => item instanceof HTMLElement,
    );
    if (!node) return null;
    return node.matches("button, a, [tabindex]")
      ? node
      : (node.querySelector<HTMLElement>("button, a, [tabindex]") ?? node);
  }

  protected override updated(changed: PropertyValues): void {
    this.#bindTrigger();
    if (changed.has("open")) {
      if (this.open) document.addEventListener("mousedown", this.#onPointerDown);
      else document.removeEventListener("mousedown", this.#onPointerDown);
    }
    if (this.open) this.querySelectorAll<HTMLElement>("[data-row]")[this.active]?.focus();
  }

  /** Atrybuty ARIA wyzwalacza; element zagnieżdżony może się jeszcze rysować, więc czekamy na niego. */
  #bindTrigger(): void {
    const node = this.slotted("trigger").find(
      (item): item is HTMLElement => item instanceof HTMLElement,
    );
    const ready = (node as { updateComplete?: Promise<unknown> } | undefined)?.updateComplete;
    void Promise.resolve(ready).then(() => {
      const trigger = this.#triggerButton();
      if (!trigger) return;
      trigger.setAttribute("aria-haspopup", "menu");
      trigger.setAttribute("aria-expanded", String(this.open));
      if (this.open) trigger.setAttribute("aria-controls", `${this.#id}-menu`);
      else trigger.removeAttribute("aria-controls");
    });
  }

  #run(item: MenuItemData): void {
    if (item.disabled) return;
    item.onSelect?.();
    this.emit("nx-select", item.id);
    this.open = false;
    this.#triggerButton()?.focus();
  }

  #onKeyDown(event: KeyboardEvent): void {
    if (!this.open) return;
    if (event.key === "Tab") {
      this.open = false;
      return;
    }
    const enabled = enabledItems(this.#entries());
    const wrap = (delta: number): number => (this.active + delta + enabled.length) % enabled.length;
    const activate = (): void => {
      const item = enabled[this.active];
      if (item) this.#run(item);
    };
    const keys: Record<string, () => void> = {
      ArrowDown: () => (this.active = wrap(1)),
      ArrowUp: () => (this.active = wrap(-1)),
      Home: () => (this.active = 0),
      End: () => (this.active = Math.max(0, enabled.length - 1)),
      Enter: activate,
      " ": activate,
      Escape: () => {
        this.open = false;
        this.#triggerButton()?.focus();
      },
    };
    const handler = keys[event.key];
    if (handler) {
      event.preventDefault();
      handler();
      return;
    }
    const letter = event.key.length === 1 ? event.key.toLowerCase() : null;
    const found = letter
      ? enabled.findIndex((item) => item.label.toLowerCase().startsWith(letter))
      : -1;
    if (found >= 0) this.active = found;
  }

  #row(item: MenuItemData, enabled: readonly MenuItemData[]): TemplateResult {
    const index = enabled.indexOf(item);
    const radio = typeof item.checked === "boolean";
    return html`<li role="none">
      <button
        type="button"
        data-row=${index >= 0 ? "" : nothing}
        role=${radio ? "menuitemradio" : "menuitem"}
        class="nx-menu__item nx-focusable"
        aria-checked=${radio ? String(item.checked) : nothing}
        aria-disabled=${ariaTrue(item.disabled === true)}
        ?disabled=${item.disabled === true}
        data-destructive=${flag(item.destructive === true)}
        data-active=${index === this.active && !item.disabled ? "true" : nothing}
        tabindex="-1"
        @mouseenter=${() => {
          if (index >= 0) this.active = index;
        }}
        @click=${() => {
          this.#run(item);
        }}
      >
        ${
          item.icon
            ? html`<span class="nx-menu__item-icon">${renderIcon(item.icon)}</span>`
            : nothing
        }
        <span class="nx-menu__item-text">
          <span class="nx-menu__item-label">${item.label}</span>
          ${
            item.description
              ? html`<span class="nx-menu__item-description">${item.description}</span>`
              : nothing
          }
        </span>
        <span class="nx-menu__item-aside"
          >${item.shortcut ? kbd(item.shortcut) : nothing}${
            item.checked
              ? html`<span class="nx-menu__check">${renderIcon("check", 16)}</span>`
              : nothing
          }</span
        >
      </button>
    </li>`;
  }

  #entry(entry: MenuEntry, enabled: readonly MenuItemData[]): TemplateResult {
    if (isItem(entry)) return this.#row(entry, enabled);
    if (entry.type === "separator") {
      return html`<li role="separator" class="nx-menu__separator"></li>`;
    }
    return html`<li role="none">
      <p class="nx-menu__group-label">${entry.label}</p>
      <ul role="group" aria-label=${entry.label}>
        ${entry.items.map((item) => this.#row(item, enabled))}
      </ul>
    </li>`;
  }

  override render(): TemplateResult {
    const entries = this.#entries();
    const enabled = enabledItems(entries);
    const declared = this.slotted().filter((node) => node instanceof NxMenuItem);
    return html`<div
      class="nx-menu"
      @keydown=${(event: KeyboardEvent) => {
        this.#onKeyDown(event);
      }}
      @click=${(event: Event) => {
        const inTrigger = this.slotted("trigger").some(
          (node) => event.target instanceof Node && node.contains(event.target),
        );
        if (!inTrigger) return;
        this.open = !this.open;
        this.active = 0;
      }}
    >
      ${this.slotted("trigger")}
      <div hidden>${declared}</div>
      ${
        this.open
          ? html`<ul
              id="${this.#id}-menu"
              role="menu"
              aria-label=${this.label}
              class="nx-menu__list"
              data-side=${this.side}
              data-align=${this.align}
            >
              ${entries.map((entry) => this.#entry(entry, enabled))}
            </ul>`
          : nothing
      }
    </div>`;
  }
}

defineElement("nx-menu", NxMenu);
defineElement("nx-menu-item", NxMenuItem, "none");

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
