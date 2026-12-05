// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/command-palette.ts
// Responsibility:   Implements command-palette.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type PropertyValues, type TemplateResult } from "lit";
import { type Shortcut } from "@nexus/design-styles";
import { ModalSync } from "../base/modal.ts";
import { defineElement, nextId, NxElement } from "../base/nx-element.ts";
import { kbd, renderIcon, spinner, type IconValue, type Renderable } from "../base/template.ts";

export type CommandGroup = "files" | "conversations" | "projects" | "commands" | "tools";
export type CommandMode = "all" | "commands" | "files" | "projects" | "help";

export interface CommandRunOptions {
  /** Pole włącza otwarcie pozycji w drugim panelu okna (Shift+Enter albo Ctrl/⌘+kliknięcie). */
  sideBySide?: boolean;
}

export interface CommandItem {
  id: string;
  group: CommandGroup;
  label: string;
  description?: string;
  icon?: IconValue;
  shortcut?: Shortcut;
  meta?: string;
  /** Pole oznacza trafienie po znaczeniu, nie po słowach. */
  semanticMatch?: boolean;
  preview?: () => Renderable;
  /** Pozycję można otworzyć w drugim panelu okna. */
  sideBySide?: boolean;
  onRun?: (options: CommandRunOptions) => void;
}

const GROUP_LABEL: Record<CommandGroup, string> = {
  files: "Pliki",
  conversations: "Rozmowy",
  projects: "Projekty",
  commands: "Polecenia",
  tools: "Narzędzia",
};

const MODE_LABEL: Record<CommandMode, string> = {
  all: "Wszystko",
  commands: "Polecenia",
  files: "Pliki",
  projects: "Projekty",
  help: "Pomoc",
};

const MODE_PREFIX: Readonly<Record<string, CommandMode>> = {
  ">": "commands",
  "@": "files",
  "#": "projects",
  "?": "help",
};

const MODE_ORDER: readonly CommandMode[] = ["all", "commands", "files", "projects", "help"];

function groupItems(items: readonly CommandItem[]): [CommandGroup, CommandItem[]][] {
  const groups = new Map<CommandGroup, CommandItem[]>();
  for (const item of items) groups.set(item.group, [...(groups.get(item.group) ?? []), item]);
  return [...groups.entries()];
}

/** Element jest paletą poleceń (Ctrl K): comboboxem z listboxem, grupami, trybami `>` `@` `#` `?` i podglądem
/** pozycji. */
export class NxCommandPalette extends NxElement {
  static override properties = {
    open: { type: Boolean, reflect: true },
    mode: { type: String },
    query: { type: String },
    items: { attribute: false },
    semantic: { type: Boolean },
    semanticToggle: { type: Boolean, attribute: "semantic-toggle" },
    loading: { type: Boolean },
    showPreview: { type: Boolean, attribute: "show-preview" },
    emptyDescription: { type: String, attribute: "empty-description" },
    active: { state: true },
  };

  declare open: boolean;
  declare mode: CommandMode;
  declare query: string;
  declare items: readonly CommandItem[];
  declare semantic: boolean;
  declare semanticToggle: boolean;
  declare loading: boolean;
  declare showPreview: boolean;
  declare emptyDescription: string;
  declare active: number;
  readonly #id = nextId("nx-command-palette");
  readonly #modal = new ModalSync();

  constructor() {
    super();
    this.open = false;
    this.mode = "all";
    this.query = "";
    this.items = [];
    this.semantic = false;
    this.semanticToggle = false;
    this.loading = false;
    this.showPreview = true;
    this.emptyDescription = "Możesz przekazać to zapytanie asystentowi – trafi do pola wiadomości.";
    this.active = 0;
  }

  protected override focusTarget(): HTMLElement | null {
    return this.querySelector<HTMLElement>("input");
  }

  protected override willUpdate(changed: PropertyValues): void {
    if (changed.has("query") || changed.has("mode") || changed.has("items")) this.active = 0;
  }

  protected override updated(changed: PropertyValues): void {
    if (!changed.has("open")) return;
    this.#modal.sync(this.querySelector<HTMLDialogElement>("dialog.nx-command-palette"), this.open);
    if (this.open) this.focusTarget()?.focus();
  }

  get #flat(): CommandItem[] {
    return groupItems(this.items).flatMap(([, list]) => list);
  }

  #setOpen(open: boolean): void {
    if (this.emit("nx-open-change", open)) this.open = open;
  }

  #setMode(mode: CommandMode): void {
    if (this.emit("nx-mode-change", mode)) this.mode = mode;
  }

  #setQuery(query: string): void {
    if (this.emit("nx-query-change", query)) this.query = query;
  }

  #run(item: CommandItem | undefined, sideBySide: boolean): void {
    if (!item) return;
    item.onRun?.(sideBySide && item.sideBySide ? { sideBySide: true } : {});
    this.emit("nx-run", { id: item.id, sideBySide: sideBySide && item.sideBySide === true });
    this.#setOpen(false);
  }

  #ask(): void {
    this.emit("nx-ask-assistant", this.query);
  }

  #onInput(value: string): void {
    const prefixed = MODE_PREFIX[value.slice(0, 1)];
    if (prefixed && this.mode === "all") {
      this.#setMode(prefixed);
      this.#setQuery(value.slice(1));
      return;
    }
    this.#setQuery(value);
  }

  #onEnter(event: KeyboardEvent): void {
    event.preventDefault();
    if (event.ctrlKey || event.metaKey) {
      this.#ask();
      this.#setOpen(false);
    } else {
      this.#run(this.#flat[this.active], event.shiftKey);
    }
  }

  #moveActive(event: KeyboardEvent): void {
    event.preventDefault();
    const count = this.#flat.length;
    const delta = event.key === "ArrowDown" ? 1 : -1;
    this.active = count ? (this.active + delta + count) % count : 0;
  }

  /** Strzałki, Enter (Shift: obok, Ctrl: zapytaj asystenta), Tab zmienia tryb, Backspace go zdejmuje. */
  #onKeyDown(event: KeyboardEvent): void {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      this.#moveActive(event);
    } else if (event.key === "Enter") {
      this.#onEnter(event);
    } else if (event.key === "Tab") {
      event.preventDefault();
      this.#setMode(MODE_ORDER[(MODE_ORDER.indexOf(this.mode) + 1) % MODE_ORDER.length] ?? "all");
    } else if (event.key === "Backspace" && !this.query && this.mode !== "all") {
      this.#setMode("all");
    }
  }

  #search(selected: CommandItem | undefined): TemplateResult {
    return html`<div class="nx-command-palette__search">
      <span class="nx-command-palette__search-icon"
        >${this.loading ? spinner("md", "ai") : renderIcon("search", 20)}</span
      >
      ${
        this.mode === "all"
          ? nothing
          : html`<nx-badge tone="accent">${MODE_LABEL[this.mode]}</nx-badge>`
      }
      <input
        type="text"
        role="combobox"
        class="nx-command-palette__input"
        aria-expanded="true"
        aria-controls="${this.#id}-list"
        aria-activedescendant=${selected ? `${this.#id}-${selected.id}` : nothing}
        aria-label="Szukaj poleceń, plików i rozmów"
        autocomplete="off"
        placeholder="Szukaj albo wpisz polecenie"
        .value=${this.query}
        @input=${(event: Event) => {
          this.#onInput((event.target as HTMLInputElement).value);
        }}
        @keydown=${(event: KeyboardEvent) => {
          this.#onKeyDown(event);
        }}
      />
      ${
        this.semanticToggle
          ? html`<button
              type="button"
              role="switch"
              class="nx-command-palette__semantic nx-focusable"
              aria-checked=${String(this.semantic)}
              @click=${() => {
                if (this.emit("nx-semantic-change", !this.semantic)) this.semantic = !this.semantic;
              }}
            >
              ${renderIcon("ai-sparkle", 14)}Po znaczeniu
            </button>`
          : nothing
      }
    </div>`;
  }

  #option(item: CommandItem, flat: readonly CommandItem[]): TemplateResult {
    const index = flat.indexOf(item);
    return html`<li
      id="${this.#id}-${item.id}"
      role="option"
      class="nx-command-palette__option"
      aria-selected=${String(index === this.active)}
      @mouseenter=${() => {
        this.active = index;
      }}
      @click=${(event: MouseEvent) => {
        this.#run(item, event.ctrlKey || event.metaKey);
      }}
    >
      ${
        item.icon
          ? html`<span class="nx-command-palette__option-icon">${renderIcon(item.icon)}</span>`
          : nothing
      }
      <span class="nx-command-palette__option-label"
        >${item.label}${
          item.description
            ? html`<span class="nx-command-palette__option-description">
                · ${item.description}</span
              >`
            : nothing
        }</span
      >
      ${item.semanticMatch ? html`<nx-badge tone="ai">trafienie po znaczeniu</nx-badge>` : nothing}
      ${item.meta ? html`<span class="nx-command-palette__option-meta">${item.meta}</span>` : nothing}
      ${item.shortcut ? kbd(item.shortcut) : nothing}
    </li>`;
  }

  #list(flat: readonly CommandItem[]): TemplateResult {
    const empty = html`<li>
      <nx-empty-state
        variant="no-results"
        heading=${this.query ? `Nic nie pasuje do „${this.query}”` : "Zacznij pisać"}
        description=${this.emptyDescription}
        .aiAction=${{
          label: "Zapytaj asystenta",
          onSelect: () => {
            this.#ask();
          },
        }}
      ></nx-empty-state>
    </li>`;
    return html`<ul
      id="${this.#id}-list"
      role="listbox"
      aria-label="Wyniki"
      class="nx-command-palette__list"
    >
      ${flat.length === 0 ? empty : nothing}
      ${groupItems(this.items).map(
        ([group, list]) =>
          html`<li role="none">
            <p class="nx-command-palette__group-label">${GROUP_LABEL[group]}</p>
            <ul role="group" aria-label=${GROUP_LABEL[group]} class="nx-command-palette__group">
              ${list.map((item) => this.#option(item, flat))}
            </ul>
          </li>`,
      )}
    </ul>`;
  }

  #footer(flat: readonly CommandItem[]): TemplateResult {
    const hint = (keys: Shortcut, text: string, end = false): TemplateResult =>
      html`<span class="nx-command-palette__hint" data-end=${end ? "" : nothing}
        >${kbd(keys)} ${text}</span
      >`;
    return html`<div class="nx-command-palette__footer">
      ${hint(["↑", "↓"], "wybór")}${hint(["⏎"], "otwórz")}${
        flat.some((item) => item.sideBySide) ? hint(["Shift", "⏎"], "otwórz obok") : nothing
      }${hint(["Ctrl", "⏎"], "zapytaj asystenta")}${hint(["Tab"], "tryb")}${hint(
        ["Esc"],
        "zamknij",
        true,
      )}
    </div>`;
  }

  override render(): TemplateResult {
    const flat = this.#flat;
    const selected = flat[this.active];
    return html`<dialog
      class="nx-command-palette"
      aria-label="Paleta poleceń"
      @cancel=${(event: Event) => {
        event.preventDefault();
        this.#setOpen(false);
      }}
      @click=${(event: Event) => {
        if (event.target === event.currentTarget) this.#setOpen(false);
      }}
    >
      <div class="nx-command-palette__panel">
        ${this.#search(selected)}
        <div class="nx-command-palette__body">
          ${this.#list(flat)}
          ${
            this.showPreview && selected?.preview
              ? html`<aside class="nx-command-palette__preview" aria-label="Podgląd pozycji">
                  ${selected.preview()}
                </aside>`
              : nothing
          }
        </div>
        ${this.#footer(flat)}
      </div>
    </dialog>`;
  }
}

/** Skrót Ctrl K albo ⌘K otwierający paletę; zwraca funkcję zdejmującą nasłuch. */
export function onCommandPaletteShortcut(onOpen: () => void): () => void {
  const onKeyDown = (event: KeyboardEvent): void => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      onOpen();
    }
  };
  window.addEventListener("keydown", onKeyDown);
  return () => {
    window.removeEventListener("keydown", onKeyDown);
  };
}

defineElement("nx-command-palette", NxCommandPalette);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
