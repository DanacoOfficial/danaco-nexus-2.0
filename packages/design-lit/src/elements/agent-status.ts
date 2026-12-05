// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/agent-status.ts
// Responsibility:   Implements agent-status.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { formatClock } from "@nexus/design-styles";
import { defineElement, nextId, NxElement } from "../base/nx-element.ts";
import { renderIcon, spinner } from "../base/template.ts";

export type AgentStepState = "queued" | "running" | "done" | "error" | "skipped";

export interface AgentStepAction {
  label: string;
  onSelect: () => void;
  primary?: boolean;
}

export interface AgentStepData {
  id: string;
  label: string;
  tool?: string;
  detail?: string;
  state: AgentStepState;
  progress?: number;
  durationMs?: number;
  error?: { message: string; actions?: readonly AgentStepAction[] };
  log?: readonly { at: string; text: string }[];
}

export interface AgentRun {
  id: string;
  state: "queued" | "running" | "done" | "error" | "stopped" | "awaiting-input";
  queuePosition?: number;
  steps: readonly AgentStepData[];
  /** Pole zawiera znacznik czasu ISO początku pracy i służy jako źródło zegara. */
  startedAt?: string;
  durationMs?: number;
  question?: { text: string; options: readonly { label: string; value: string }[] };
}

const MS_PER_SECOND = 1000;

function progressOf(run: AgentRun): { label: string | undefined; number: number } {
  const running = run.steps.find((step) => step.state === "running");
  const done = run.steps.filter((step) => step.state === "done").length;
  return { label: running?.label, number: running ? run.steps.indexOf(running) + 1 : done };
}

function queuedHeading(queuePosition: number | undefined): string {
  return queuePosition ? `W kolejce · przed tym zadaniem: ${String(queuePosition)}` : "W kolejce";
}

function headingOf(run: AgentRun): string {
  const { label, number } = progressOf(run);
  const total = String(run.steps.length);
  switch (run.state) {
    case "queued":
      return queuedHeading(run.queuePosition);
    case "running":
      return `${label ?? "Pracuję…"} · krok ${String(number)} z ${total}`;
    case "done":
      return `Zakończono: ${total} kroków`;
    case "error":
      return "Krok nie powiódł się";
    case "stopped":
      return `Zatrzymano na kroku ${String(number)} z ${total} · wykonane kroki zachowano`;
    case "awaiting-input":
      return run.question?.text ?? "Czekam na decyzję";
  }
}

function isLogVisible(step: AgentStepData): boolean {
  const hasLog = (step.log?.length ?? 0) > 0;
  return hasLog && (step.state === "running" || step.state === "error");
}

const STATE_TONE: Partial<Record<AgentRun["state"], [string, string]>> = {
  done: ["success", "status-success"],
  error: ["danger", "status-error"],
  stopped: ["warning", "status-warning"],
  "awaiting-input": ["info", "status-info"],
};

const STEP_ICON: Record<Exclude<AgentStepState, "running">, string> = {
  queued: "circle-dashed",
  done: "status-success",
  error: "status-error",
  skipped: "circle-dashed",
};

/**
 * Element jest kartą pracy agenta: plan kroków, krok bieżący, zegar, dziennik i zatrzymanie. Działania
 * zgłaszają `nx-stop`, `nx-resume`, `nx-cancel`, `nx-retry-step`, `nx-skip-step` i `nx-answer`;
 * przyciski wznowienia, anulowania, ponowienia i pominięcia pokazują atrybuty `can-*`.
 */
export class NxAgentStatus extends NxElement {
  static override properties = {
    run: { attribute: false },
    expanded: { type: Boolean },
    canResume: { type: Boolean, attribute: "can-resume" },
    canCancel: { type: Boolean, attribute: "can-cancel" },
    canRetry: { type: Boolean, attribute: "can-retry" },
    canSkip: { type: Boolean, attribute: "can-skip" },
    now: { state: true },
  };

  declare run: AgentRun;
  /** Pole przechowuje własny stan zwinięcia: początkowo karta jest rozwinięta podczas pracy, błędu i pytania. */
  declare expanded: boolean | undefined;
  declare canResume: boolean;
  declare canCancel: boolean;
  declare canRetry: boolean;
  declare canSkip: boolean;
  declare now: number;
  #open: boolean | undefined;
  #timer: ReturnType<typeof setInterval> | null = null;
  readonly #id = nextId("nx-agent-status");

  constructor() {
    super();
    this.run = { id: "", state: "queued", steps: [] };
    this.canResume = false;
    this.canCancel = false;
    this.canRetry = false;
    this.canSkip = false;
    this.now = Date.now();
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    this.#stopClock();
  }

  #stopClock(): void {
    if (this.#timer) clearInterval(this.#timer);
    this.#timer = null;
  }

  protected override updated(): void {
    const ticking = this.run.state === "running" && this.run.startedAt !== undefined;
    if (!ticking) {
      this.#stopClock();
      return;
    }
    this.#timer ??= setInterval(() => {
      this.now = Date.now();
    }, MS_PER_SECOND);
  }

  get #isExpanded(): boolean {
    const state = this.run.state;
    return (
      this.expanded ??
      this.#open ??
      (state === "running" || state === "error" || state === "awaiting-input")
    );
  }

  #elapsed(): number {
    const { state, startedAt, durationMs } = this.run;
    if (state === "running" && startedAt) return this.now - new Date(startedAt).getTime();
    return durationMs ?? 0;
  }

  #toggle(): void {
    const next = !this.#isExpanded;
    this.#open = next;
    if (this.emit("nx-expanded-change", next)) this.expanded = next;
    this.requestUpdate();
  }

  #stateIndicator(): TemplateResult {
    const tone = STATE_TONE[this.run.state];
    return html`<span class="nx-agent-status__state" data-tone=${tone?.[0] ?? nothing}>
      ${
        tone
          ? renderIcon(tone[1], 20)
          : html`<span
              class="nx-agent-status__dot"
              data-active=${this.run.state === "running" ? "" : nothing}
            ></span>`
      }
    </span>`;
  }

  #header(): TemplateResult {
    const { state } = this.run;
    const expanded = this.#isExpanded;
    return html`<div class="nx-agent-status__header">
      ${this.#stateIndicator()}
      <p class="nx-agent-status__heading">${headingOf(this.run)}</p>
      <span class="nx-agent-status__clock">${formatClock(this.#elapsed())}</span>
      ${
        state === "running"
          ? html`<nx-button
              variant="secondary"
              size="sm"
              icon-start="stop"
              shortcut="Esc"
              @click=${() => this.emit("nx-stop")}
              >Zatrzymaj</nx-button
            >`
          : nothing
      }
      ${
        state === "queued" && this.canCancel
          ? html`<nx-button variant="ghost" size="sm" @click=${() => this.emit("nx-cancel")}
              >Anuluj</nx-button
            >`
          : nothing
      }
      ${
        state === "stopped" && this.canResume
          ? html`<nx-button variant="secondary" size="sm" @click=${() => this.emit("nx-resume")}
              >Wznów</nx-button
            >`
          : nothing
      }
      <nx-icon-button
        icon="chevron-down"
        label=${expanded ? "Zwiń kroki" : "Rozwiń kroki"}
        size="sm"
        .expanded=${expanded}
        controls="${this.#id}-steps"
        @click=${() => {
          this.#toggle();
        }}
      ></nx-icon-button>
    </div>`;
  }

  #stepError(step: AgentStepData): TemplateResult | typeof nothing {
    if (!step.error) return nothing;
    return html`<div class="nx-agent-status__error">
      <span>${step.error.message}</span>
      <div class="nx-agent-status__error-actions">
        ${step.error.actions?.map(
          (action) =>
            html`<nx-button
              variant=${action.primary ? "secondary" : "ghost"}
              size="sm"
              @click=${() => {
                action.onSelect();
              }}
              >${action.label}</nx-button
            >`,
        )}
        ${
          this.canRetry
            ? html`<nx-button
                variant="secondary"
                size="sm"
                @click=${() => this.emit("nx-retry-step", step.id)}
                >Ponów krok</nx-button
              >`
            : nothing
        }
        ${
          this.canSkip
            ? html`<nx-button
                variant="ghost"
                size="sm"
                @click=${() => this.emit("nx-skip-step", step.id)}
                >Pomiń krok</nx-button
              >`
            : nothing
        }
      </div>
    </div>`;
  }

  #stepTitle(step: AgentStepData): TemplateResult {
    return html`<div class="nx-agent-status__step-title">
      <span class="nx-agent-status__step-label">${step.label}</span>
      ${step.tool ? html`<nx-badge tone="ai">${step.tool}</nx-badge>` : nothing}
      ${
        step.durationMs === undefined
          ? nothing
          : html`<span class="nx-agent-status__step-meta"
              >${(step.durationMs / MS_PER_SECOND).toFixed(1)} s</span
            >`
      }
    </div>`;
  }

  #step(step: AgentStepData): TemplateResult {
    return html`<li class="nx-agent-status__step" data-state=${step.state}>
      <span class="nx-agent-status__step-icon"
        >${
          step.state === "running" ? spinner("md", "ai") : renderIcon(STEP_ICON[step.state], 20)
        }</span
      >
      <div class="nx-agent-status__step-body">
        ${this.#stepTitle(step)}
        ${step.detail ? html`<span class="nx-agent-status__detail">${step.detail}</span>` : nothing}
        ${
          step.state === "queued"
            ? html`<span class="nx-agent-status__step-meta">w kolejce</span>`
            : nothing
        }
        ${
          step.state === "running" && step.progress !== undefined
            ? html`<nx-progress
                tone="ai"
                .value=${step.progress}
                .valueText=${step.detail}
              ></nx-progress>`
            : nothing
        }
        ${this.#stepError(step)}
        ${
          isLogVisible(step)
            ? html`<pre class="nx-agent-status__log">
${step.log?.map((entry) => `${entry.at}  ${entry.text}`).join("\n")}</pre>`
            : nothing
        }
      </div>
    </li>`;
  }

  #question(): TemplateResult | typeof nothing {
    const { state, question } = this.run;
    if (state !== "awaiting-input" || !question) return nothing;
    return html`<div class="nx-agent-status__question">
      ${question.options.map(
        (option, index) =>
          html`<nx-button
            variant=${index === 0 ? "primary" : "secondary"}
            size="sm"
            @click=${() => this.emit("nx-answer", option.value)}
            >${option.label}</nx-button
          >`,
      )}
    </div>`;
  }

  override render(): TemplateResult {
    const alert = this.run.state === "error";
    return html`<section
      class="nx-agent-status"
      data-state=${this.run.state}
      role=${alert ? "alert" : "status"}
      aria-live=${alert ? "assertive" : "polite"}
    >
      ${this.#header()}${this.#question()}
      ${
        this.#isExpanded
          ? html`<ol id="${this.#id}-steps" class="nx-agent-status__steps">
              ${this.run.steps.map((step) => this.#step(step))}
            </ol>`
          : nothing
      }
    </section>`;
  }
}

defineElement("nx-agent-status", NxAgentStatus);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
