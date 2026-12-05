// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/select-keys.ts
// Responsibility:   Implements select-keys.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { KeyboardEvent } from "react";
import type { SelectOption } from "./select.tsx";

export interface KeyContext {
  open: boolean;
  disabled: boolean;
  options: readonly SelectOption<string>[];
  active: number;
  setOpen: (open: boolean) => void;
  setActive: (index: number) => void;
  choose: (index: number) => void;
  focusTrigger: () => void;
}

function openOnKey(event: KeyboardEvent, ctx: KeyContext, activating: boolean): void {
  if (activating || event.key === "ArrowDown") {
    event.preventDefault();
    ctx.setOpen(true);
  }
}

function stepActive(event: KeyboardEvent, ctx: KeyContext): void {
  event.preventDefault();
  const enabled = ctx.options.flatMap((option, index) => (option.disabled ? [] : [index]));
  const delta = event.key === "ArrowDown" ? 1 : -1;
  const position = enabled.indexOf(ctx.active);
  ctx.setActive(enabled[(position + delta + enabled.length) % enabled.length] ?? ctx.active);
}

function jumpToLetter(event: KeyboardEvent, ctx: KeyContext): void {
  const letter = event.key.toLowerCase();
  const found = ctx.options.findIndex(
    (o) => !o.disabled && o.label.toLowerCase().startsWith(letter),
  );
  if (found >= 0) ctx.setActive(found);
}

function handleOpenKey(event: KeyboardEvent, ctx: KeyContext, activating: boolean): void {
  if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    stepActive(event, ctx);
  } else if (activating) {
    event.preventDefault();
    ctx.choose(ctx.active);
  } else if (event.key === "Escape") {
    event.preventDefault();
    ctx.setOpen(false);
    ctx.focusTrigger();
  } else if (event.key.length === 1) {
    jumpToLetter(event, ctx);
  }
}

/** Funkcja obsługuje klawiaturę listy: strzałki, Enter, Spację, Esc oraz przejście do pozycji po pierwszej literze. */
export function handleSelectKey(event: KeyboardEvent, ctx: KeyContext): void {
  if (ctx.disabled) return;
  const activating = event.key === "Enter" || event.key === " ";
  if (ctx.open) handleOpenKey(event, ctx, activating);
  else openOnKey(event, ctx, activating);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
