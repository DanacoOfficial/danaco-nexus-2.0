// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/toast-region.ts
// Responsibility:   Implements toast-region.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { tokenMs } from "@nexus/design-styles";
import { defineElement, NxElement } from "../base/nx-element.ts";
import { renderIcon, spinner, type Renderable } from "../base/template.ts";

export type ToastVariant = "success" | "error" | "warning" | "info" | "progress" | "undo";

export interface ToastAction {
  label: string;
  onSelect: () => void;
}

export interface ToastOptions {
  id?: string;
  variant: ToastVariant;
  title: string;
  description?: string;
  progress?: { value?: number; label?: string };
  actions?: readonly ToastAction[];
  /** `null` zostawia dymek do ręcznego zamknięcia; brak wartości bierze czas z tokenu wariantu. */
  durationMs?: number | null;
}

export interface ToastData extends ToastOptions {
  id: string;
}

/** Token czasu widoczności wariantu; `null` oznacza dymek do ręcznego zamknięcia. */
const DURATION_TOKEN: Record<ToastVariant, string | null> = {
  success: "--nx-delay-toast",
  error: null,
  warning: "--nx-delay-toast-long",
  info: "--nx-delay-toast",
  progress: null,
  undo: "--nx-delay-toast-long",
};

const ICON: Record<Exclude<ToastVariant, "progress">, string> = {
  success: "status-success",
  error: "status-error",
  warning: "status-warning",
  info: "status-info",
  undo: "status-info",
};

function durationOf(toast: ToastData): number | null {
  if (toast.durationMs !== undefined) return toast.durationMs;
  const token = DURATION_TOKEN[toast.variant];
  return token ? tokenMs(token) : null;
}

/**
 * Region powiadomień i jego interfejs programistyczny (`show`, `patch`, `dismiss`), czyli to,
 * co w React daje `ToastProvider` z `useToast`. Region istnieje w drzewie przed pierwszym
 * dymkiem, więc czytniki ekranu go znają.
 */
export class NxToastRegion extends NxElement {
  static override properties = {
    toasts: { attribute: false },
    max: { type: Number },
    paused: { state: true },
  };

  declare toasts: readonly ToastData[];
  /** Ile dymków widać naraz; starsze są usuwane. */
  declare max: number;
  declare paused: ReadonlySet<string>;
  readonly #timers = new Map<string, ReturnType<typeof setTimeout>>();
  #counter = 0;

  constructor() {
    super();
    this.toasts = [];
    this.max = 3;
    this.paused = new Set();
  }

  show(options: ToastOptions): string {
    this.#counter += 1;
    const id = options.id ?? `toast-${String(this.#counter)}`;
    this.toasts = [...this.toasts.filter((toast) => toast.id !== id), { ...options, id }].slice(
      -this.max,
    );
    return id;
  }

  patch(id: string, options: Partial<ToastOptions>): void {
    this.toasts = this.toasts.map((toast) => (toast.id === id ? { ...toast, ...options } : toast));
  }

  dismiss(id: string): void {
    this.toasts = this.toasts.filter((toast) => toast.id !== id);
    this.emit("nx-dismiss", id);
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    for (const timer of this.#timers.values()) clearTimeout(timer);
    this.#timers.clear();
  }

  /** Odliczanie do zamknięcia; wskazanie kursorem i fokus je wstrzymują, wznowienie liczy od nowa. */
  protected override updated(): void {
    const live = new Set(this.toasts.map((toast) => toast.id));
    for (const [id, timer] of this.#timers) {
      if (!live.has(id) || this.paused.has(id)) {
        clearTimeout(timer);
        this.#timers.delete(id);
      }
    }
    for (const toast of this.toasts) {
      const duration = durationOf(toast);
      if (duration === null || this.paused.has(toast.id) || this.#timers.has(toast.id)) continue;
      this.#timers.set(
        toast.id,
        setTimeout(() => {
          this.dismiss(toast.id);
        }, duration),
      );
    }
  }

  #setPaused(id: string, paused: boolean): void {
    const next = new Set(this.paused);
    if (paused) next.add(id);
    else next.delete(id);
    this.paused = next;
  }

  #body(toast: ToastData): TemplateResult {
    return html`<div class="nx-toast__body">
      <p class="nx-toast__title">${toast.title}</p>
      ${
        toast.description
          ? html`<p class="nx-toast__description">${toast.description}</p>`
          : nothing
      }
      ${
        toast.variant === "progress"
          ? html`<nx-progress
              tone="ai"
              .value=${toast.progress?.value}
              .valueText=${toast.progress?.label}
            ></nx-progress>`
          : nothing
      }
      ${
        toast.actions?.length
          ? html`<div class="nx-toast__actions">
              ${toast.actions.map(
                (action) =>
                  html`<nx-button
                    variant="ghost"
                    size="sm"
                    @click=${() => {
                      action.onSelect();
                    }}
                    >${action.label}</nx-button
                  >`,
              )}
            </div>`
          : nothing
      }
    </div>`;
  }

  #item(toast: ToastData): TemplateResult {
    const isError = toast.variant === "error";
    const icon: Renderable =
      toast.variant === "progress" ? spinner("md", "ai") : renderIcon(ICON[toast.variant], 20);
    return html`<div
      class="nx-toast"
      data-variant=${toast.variant}
      role=${isError ? "alert" : "status"}
      aria-live=${isError ? "assertive" : "polite"}
      @keydown=${(event: KeyboardEvent) => {
        if (event.key === "Escape") this.dismiss(toast.id);
      }}
      @pointerenter=${() => {
        this.#setPaused(toast.id, true);
      }}
      @pointerleave=${() => {
        this.#setPaused(toast.id, false);
      }}
      @focusin=${() => {
        this.#setPaused(toast.id, true);
      }}
      @focusout=${() => {
        this.#setPaused(toast.id, false);
      }}
    >
      <span class="nx-toast__icon">${icon}</span>
      ${this.#body(toast)}
      <nx-icon-button
        icon="close"
        label="Zamknij powiadomienie"
        size="sm"
        hide-tooltip
        @click=${() => {
          this.dismiss(toast.id);
        }}
      ></nx-icon-button>
    </div>`;
  }

  override render(): TemplateResult {
    return html`<div role="region" aria-label="Powiadomienia" class="nx-toast-region">
      ${this.toasts.map((toast) => this.#item(toast))}
    </div>`;
  }
}

defineElement("nx-toast-region", NxToastRegion);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
