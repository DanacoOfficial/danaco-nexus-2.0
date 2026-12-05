// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/table.ts
// Responsibility:   Implements table.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { defineElement, nextId, NxElement } from "../base/nx-element.ts";
import { inlineStyle } from "../base/inline-style.ts";
import { ariaTrue, attr, flag, renderIcon, type Renderable } from "../base/template.ts";

export interface TableColumn<T = unknown> {
  key: string;
  label: string;
  /** Pole włącza wyrównanie do prawej i cyfry tabelaryczne. */
  numeric?: boolean;
  sortable?: boolean;
  width?: string;
  render: (row: T) => Renderable;
}

export interface TableSort {
  key: string;
  direction: "asc" | "desc";
}

const SKELETON_ROWS = 4;

function ariaSort(active: boolean, sort: TableSort | undefined, sortable: boolean | undefined) {
  if (active) return sort?.direction === "asc" ? "ascending" : "descending";
  return sortable ? "none" : undefined;
}

/** Element jest tabelą z sortowaniem i zaznaczaniem; kolumny liczbowe wyrównuje do prawej, a wczytywanie pokazuje
/** przez szkielet. */
export class NxTable<T = unknown> extends NxElement {
  static override properties = {
    label: { type: String },
    columns: { attribute: false },
    rows: { attribute: false },
    rowId: { attribute: false },
    sort: { attribute: false },
    selectedIds: { attribute: false },
    openable: { type: Boolean },
    loading: { type: Boolean },
    density: { type: String },
  };

  declare label: string;
  declare columns: readonly TableColumn<T>[];
  declare rows: readonly T[];
  /** Funkcja zwraca identyfikator wiersza; domyślnie jest to pole `id`. */
  declare rowId: (row: T) => string;
  declare sort: TableSort | undefined;
  /** Lista zaznaczonych identyfikatorów włącza zaznaczanie wierszy. */
  declare selectedIds: readonly string[] | undefined;
  /** Wiersze są celem fokusu i zgłaszają `nx-open` (Enter, dwukrotne kliknięcie). */
  declare openable: boolean;
  declare loading: boolean;
  declare density: "default" | "touch";
  readonly #id = nextId("nx-table");

  constructor() {
    super();
    this.label = "";
    this.columns = [];
    this.rows = [];
    this.rowId = (row) => String((row as { id?: unknown }).id);
    this.openable = false;
    this.loading = false;
    this.density = "default";
  }

  get #selectable(): boolean {
    return this.selectedIds !== undefined;
  }

  get #selected(): ReadonlySet<string> {
    return new Set(this.selectedIds);
  }

  #allSelected(): boolean | "mixed" {
    const size = this.#selected.size;
    if (this.rows.length > 0 && size === this.rows.length) return true;
    return size === 0 ? false : "mixed";
  }

  #setSelection(ids: string[]): void {
    if (this.emit("nx-selection-change", ids)) this.selectedIds = ids;
  }

  #select(rowKey: string, checked: boolean): void {
    const next = new Set(this.#selected);
    if (checked) next.add(rowKey);
    else next.delete(rowKey);
    this.#setSelection([...next]);
  }

  #sortBy(column: TableColumn<T>): void {
    if (!column.sortable) return;
    const ascending = this.sort?.key === column.key && this.sort.direction === "asc";
    const next: TableSort = { key: column.key, direction: ascending ? "desc" : "asc" };
    if (this.emit("nx-sort-change", next)) this.sort = next;
  }

  #checkbox(checked: boolean | "mixed", name: string, onChange: (value: boolean) => void) {
    return html`<nx-checkbox
      .checked=${checked === true}
      .mixed=${checked === "mixed"}
      accessible-name=${name}
      @nx-change=${(event: CustomEvent<{ checked: boolean }>) => {
        event.preventDefault();
        event.stopPropagation();
        onChange(event.detail.checked);
      }}
    ></nx-checkbox>`;
  }

  #headCell(column: TableColumn<T>): TemplateResult {
    const active = this.sort?.key === column.key;
    const icon = active ? (this.sort?.direction === "asc" ? "arrow-up" : "arrow-down") : "sort";
    return html`<th
      scope="col"
      class="nx-table__head-cell"
      data-numeric=${flag(column.numeric === true)}
      aria-sort=${attr(ariaSort(active, this.sort, column.sortable))}
      ${inlineStyle({ "inline-size": column.width })}
    >
      ${
        column.sortable
          ? html`<button
              type="button"
              class="nx-table__sort nx-focusable"
              data-active=${flag(active)}
              @click=${() => {
                this.#sortBy(column);
              }}
            >
              ${column.label}${renderIcon(icon, 14)}
            </button>`
          : column.label
      }
    </th>`;
  }

  #head(): TemplateResult {
    return html`<thead class="nx-table__head">
      <tr class="nx-table__head-row">
        ${
          this.#selectable
            ? html`<th scope="col" class="nx-table__head-cell nx-table__select-cell">
                ${this.#checkbox(this.#allSelected(), "Zaznacz wszystkie wiersze", (checked) => {
                  this.#setSelection(checked ? this.rows.map(this.rowId) : []);
                })}
              </th>`
            : nothing
        }
        ${this.columns.map((column) => this.#headCell(column))}
      </tr>
    </thead>`;
  }

  #row(row: T, index: number): TemplateResult {
    const key = this.rowId(row);
    const selected = this.#selected.has(key);
    const position = index + 1;
    return html`<tr
      id="${this.#id}-${index}"
      class="nx-table__row"
      aria-rowindex=${position}
      aria-selected=${this.#selectable ? String(selected) : nothing}
      tabindex=${this.openable ? "0" : nothing}
      @keydown=${(event: KeyboardEvent) => {
        if (event.key === "Enter") this.emit("nx-open", row);
        if (event.key === " " && this.#selectable && event.target === event.currentTarget) {
          event.preventDefault();
          this.#select(key, !selected);
        }
      }}
      @dblclick=${() => this.emit("nx-open", row)}
    >
      ${
        this.#selectable
          ? html`<td class="nx-table__cell nx-table__select-cell">
              ${this.#checkbox(selected, `Zaznacz wiersz ${String(position)}`, (checked) => {
                this.#select(key, checked);
              })}
            </td>`
          : nothing
      }
      ${this.columns.map(
        (column) =>
          html`<td class="nx-table__cell" data-numeric=${flag(column.numeric === true)}>
            ${column.render(row)}
          </td>`,
      )}
    </tr>`;
  }

  #skeletonRows(): TemplateResult[] {
    return Array.from(
      { length: SKELETON_ROWS },
      () =>
        html`<tr class="nx-table__row">
          ${this.#selectable ? html`<td class="nx-table__cell"></td>` : nothing}
          ${this.columns.map(
            () => html`<td class="nx-table__cell"><nx-skeleton></nx-skeleton></td>`,
          )}
        </tr>`,
    );
  }

  override render(): TemplateResult {
    if (!this.loading && this.rows.length === 0 && this.hasSlotted("empty")) {
      return html`<div class="nx-table-wrap">${this.slotted("empty")}</div>`;
    }
    return html`<div class="nx-table-wrap">
      <table
        class="nx-table"
        data-density=${this.density}
        aria-label=${this.label}
        aria-busy=${ariaTrue(this.loading)}
        aria-rowcount=${this.rows.length}
      >
        ${this.#head()}
        <tbody>
          ${
            this.loading
              ? this.#skeletonRows()
              : this.rows.map((row, index) => this.#row(row, index))
          }
        </tbody>
      </table>
    </div>`;
  }
}

defineElement("nx-table", NxTable);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
