// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/agent-status.tsx
// Responsibility:   Implements agent-status.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useId, useState, type ReactNode } from "react";
import {
  IconChevronDown,
  IconCircleDashed,
  IconStatusError,
  IconStatusInfo,
  IconStatusSuccess,
  IconStatusWarning,
  IconStop,
} from "@nexus/design-icons/react";
import { formatClock } from "@nexus/design-styles";
import { cx, type BaseProps } from "../types.ts";
import { Badge } from "./badge.tsx";
import { Button, IconButton } from "./button.tsx";
import { Progress, Spinner } from "./progress.tsx";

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

export interface AgentStatusProps extends BaseProps {
  run: AgentRun;
  expanded?: boolean;
  onExpandedChange?: (expanded: boolean) => void;
  onStop: () => void;
  onResume?: () => void;
  onCancel?: () => void;
  onRetryStep?: (stepId: string) => void;
  onSkipStep?: (stepId: string) => void;
  onAnswer?: (value: string) => void;
}

const MS_PER_SECOND = 1000;

export { formatClock };

function useElapsed(run: AgentRun): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (run.state !== "running" || !run.startedAt) return;
    const timer = setInterval(() => {
      setNow(Date.now());
    }, MS_PER_SECOND);
    return () => {
      clearInterval(timer);
    };
  }, [run.startedAt, run.state]);
  if (run.state === "running" && run.startedAt) return now - new Date(run.startedAt).getTime();
  return run.durationMs ?? 0;
}

const STEP_ICON: Record<AgentStepState, ReactNode> = {
  queued: <IconCircleDashed size={20} />,
  running: <Spinner size="md" tone="ai" />,
  done: <IconStatusSuccess size={20} />,
  error: <IconStatusError size={20} />,
  skipped: <IconCircleDashed size={20} />,
};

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

function StateIndicator({ state }: { state: AgentRun["state"] }) {
  const tones: Partial<Record<AgentRun["state"], [string, ReactNode]>> = {
    done: ["success", <IconStatusSuccess size={20} key="done" />],
    error: ["danger", <IconStatusError size={20} key="error" />],
    stopped: ["warning", <IconStatusWarning size={20} key="stopped" />],
    "awaiting-input": ["info", <IconStatusInfo size={20} key="input" />],
  };
  const tone = tones[state];
  return (
    <span className="nx-agent-status__state" data-tone={tone?.[0]}>
      {tone ? (
        tone[1]
      ) : (
        <span className="nx-agent-status__dot" data-active={state === "running" ? "" : undefined} />
      )}
    </span>
  );
}

interface StepProps {
  step: AgentStepData;
  onRetry: ((stepId: string) => void) | undefined;
  onSkip: ((stepId: string) => void) | undefined;
}

function StepError({
  step,
  onRetry,
  onSkip,
}: StepProps & { step: AgentStepData & { error: NonNullable<AgentStepData["error"]> } }) {
  return (
    <div className="nx-agent-status__error">
      <span>{step.error.message}</span>
      <div className="nx-agent-status__error-actions">
        {step.error.actions?.map((action) => (
          <Button
            key={action.label}
            variant={action.primary ? "secondary" : "ghost"}
            size="sm"
            onClick={action.onSelect}
          >
            {action.label}
          </Button>
        ))}
        {onRetry ? (
          <Button
            variant="secondary"
            size="sm"
            onClick={() => {
              onRetry(step.id);
            }}
          >
            Ponów krok
          </Button>
        ) : null}
        {onSkip ? (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              onSkip(step.id);
            }}
          >
            Pomiń krok
          </Button>
        ) : null}
      </div>
    </div>
  );
}

function StepTitle({ step }: { step: AgentStepData }) {
  return (
    <div className="nx-agent-status__step-title">
      <span className="nx-agent-status__step-label">{step.label}</span>
      {step.tool ? <Badge tone="ai">{step.tool}</Badge> : null}
      {step.durationMs === undefined ? null : (
        <span className="nx-agent-status__step-meta">
          {(step.durationMs / MS_PER_SECOND).toFixed(1)} s
        </span>
      )}
    </div>
  );
}

function isLogVisible(step: AgentStepData): boolean {
  const hasLog = (step.log?.length ?? 0) > 0;
  return hasLog && (step.state === "running" || step.state === "error");
}

function Step({ step, onRetry, onSkip }: StepProps) {
  return (
    <li className="nx-agent-status__step" data-state={step.state}>
      <span className="nx-agent-status__step-icon">{STEP_ICON[step.state]}</span>
      <div className="nx-agent-status__step-body">
        <StepTitle step={step} />
        {step.detail ? <span className="nx-agent-status__detail">{step.detail}</span> : null}
        {step.state === "queued" ? (
          <span className="nx-agent-status__step-meta">w kolejce</span>
        ) : null}
        {step.state === "running" && step.progress !== undefined ? (
          <Progress value={step.progress} tone="ai" valueText={step.detail} />
        ) : null}
        {step.error ? (
          <StepError step={{ ...step, error: step.error }} onRetry={onRetry} onSkip={onSkip} />
        ) : null}
        {isLogVisible(step) ? (
          <pre className="nx-agent-status__log">
            {step.log?.map((entry) => `${entry.at}  ${entry.text}`).join("\n")}
          </pre>
        ) : null}
      </div>
    </li>
  );
}

interface HeaderProps {
  run: AgentRun;
  elapsed: number;
  expanded: boolean;
  stepsId: string;
  props: AgentStatusProps;
  onToggle: () => void;
}

function AgentHeader({ run, elapsed, expanded, stepsId, props, onToggle }: HeaderProps) {
  return (
    <div className="nx-agent-status__header">
      <StateIndicator state={run.state} />
      <p className="nx-agent-status__heading">{headingOf(run)}</p>
      <span className="nx-agent-status__clock">{formatClock(elapsed)}</span>
      {run.state === "running" ? (
        <Button
          variant="secondary"
          size="sm"
          iconStart={<IconStop size={14} />}
          onClick={props.onStop}
          shortcut={["Esc"]}
        >
          Zatrzymaj
        </Button>
      ) : null}
      {run.state === "queued" && props.onCancel ? (
        <Button variant="ghost" size="sm" onClick={props.onCancel}>
          Anuluj
        </Button>
      ) : null}
      {run.state === "stopped" && props.onResume ? (
        <Button variant="secondary" size="sm" onClick={props.onResume}>
          Wznów
        </Button>
      ) : null}
      <IconButton
        icon={
          <IconChevronDown
            size={16}
            className="nx-agent-status__chevron"
            data-expanded={String(expanded)}
          />
        }
        label={expanded ? "Zwiń kroki" : "Rozwiń kroki"}
        size="sm"
        aria-expanded={expanded}
        aria-controls={stepsId}
        onClick={onToggle}
      />
    </div>
  );
}

function QuestionOptions({
  question,
  onAnswer,
}: {
  question: NonNullable<AgentRun["question"]>;
  onAnswer: ((value: string) => void) | undefined;
}) {
  return (
    <div className="nx-agent-status__question">
      {question.options.map((option, index) => (
        <Button
          key={option.value}
          variant={index === 0 ? "primary" : "secondary"}
          size="sm"
          onClick={() => {
            onAnswer?.(option.value);
          }}
        >
          {option.label}
        </Button>
      ))}
    </div>
  );
}

/** Komponent jest kartą pracy agenta: plan kroków, krok bieżący, zegar, dziennik i zatrzymanie. */
export function AgentStatus(props: AgentStatusProps) {
  const { run, expanded, onExpandedChange, onRetryStep, onSkipStep, onAnswer, className } = props;
  const id = useId();
  const [ownExpanded, setOwnExpanded] = useState(
    run.state === "running" || run.state === "error" || run.state === "awaiting-input",
  );
  const isExpanded = expanded ?? ownExpanded;
  const elapsed = useElapsed(run);
  const alert = run.state === "error";
  const toggle = () => {
    setOwnExpanded(!isExpanded);
    onExpandedChange?.(!isExpanded);
  };

  return (
    <section
      className={cx("nx-agent-status", className)}
      data-state={run.state}
      data-testid={props["data-testid"]}
      role={alert ? "alert" : "status"}
      aria-live={alert ? "assertive" : "polite"}
    >
      <AgentHeader
        run={run}
        elapsed={elapsed}
        expanded={isExpanded}
        stepsId={`${id}-steps`}
        props={props}
        onToggle={toggle}
      />
      {run.state === "awaiting-input" && run.question ? (
        <QuestionOptions question={run.question} onAnswer={onAnswer} />
      ) : null}
      {isExpanded ? (
        <ol id={`${id}-steps`} className="nx-agent-status__steps">
          {run.steps.map((step) => (
            <Step key={step.id} step={step} onRetry={onRetryStep} onSkip={onSkipStep} />
          ))}
        </ol>
      ) : null}
    </section>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
