// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/react/search.tsx
// Responsibility:   Implements search.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useId, useRef, useState, type RefObject } from "react";
import { IconSearch, IconClose } from "@nexus/design-icons/react";
import { matchesSearchShortcut, pl } from "../core/index.ts";

export interface SearchProps {
  offline: boolean;
  compact: boolean;
  shortcut: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSubmit: (query: string) => void;
}

function useShortcut(
  shortcut: string,
  input: RefObject<HTMLInputElement | null>,
  openSearch: () => void,
): void {
  useEffect(() => {
    const listener = (event: KeyboardEvent): void => {
      if (!matchesSearchShortcut(event, shortcut)) return;
      event.preventDefault();
      openSearch();
      requestAnimationFrame(() => {
        input.current?.focus();
      });
    };
    document.addEventListener("keydown", listener);
    return () => {
      document.removeEventListener("keydown", listener);
    };
  }, [shortcut, input, openSearch]);
}

function SearchToggle({
  open,
  toggle,
  onOpen,
}: {
  open: boolean;
  toggle: RefObject<HTMLButtonElement | null>;
  onOpen: () => void;
}) {
  return (
    <button
      ref={toggle}
      type="button"
      className="nx-shell__button nx-shell__search-toggle nx-focusable"
      aria-label={pl.shell.searchOpen}
      aria-expanded={open}
      onClick={onOpen}
    >
      <IconSearch size={22} />
    </button>
  );
}

interface FieldProps {
  offline: boolean;
  showClose: boolean;
  input: RefObject<HTMLInputElement | null>;
  onSubmit: (query: string) => void;
  onEscape: () => void;
  onClose: () => void;
}

function SearchField({ offline, showClose, input, onSubmit, onEscape, onClose }: FieldProps) {
  const hintId = useId();
  const [query, setQuery] = useState("");
  return (
    <form
      className="nx-shell__search"
      role="search"
      onSubmit={(event) => {
        event.preventDefault();
        const trimmed = query.trim();
        if (trimmed !== "" && !offline) onSubmit(trimmed);
      }}
      onKeyDown={(event) => {
        if (event.key === "Escape") onEscape();
      }}
    >
      <input
        ref={input}
        type="search"
        className="nx-shell__search-input nx-focusable"
        name="q"
        aria-label={pl.shell.searchLabel}
        placeholder={pl.shell.searchPlaceholder}
        autoComplete="off"
        disabled={offline}
        aria-describedby={offline ? hintId : undefined}
        value={query}
        onChange={(event) => {
          setQuery(event.target.value);
        }}
      />
      {offline ? (
        <span id={hintId} className="nx-visually-hidden">
          {pl.shell.searchOffline}
        </span>
      ) : null}
      {showClose ? (
        <button
          type="button"
          className="nx-shell__button nx-focusable"
          aria-label={pl.shell.searchClose}
          onClick={onClose}
        >
          <IconClose size={20} />
        </button>
      ) : null}
    </form>
  );
}

/** Pole wyszukiwania; w układzie wąskim przycisk otwiera pole na całą szerokość paska. */
export function ShellSearch({
  offline,
  compact,
  shortcut,
  open,
  onOpenChange,
  onSubmit,
}: SearchProps) {
  const input = useRef<HTMLInputElement>(null);
  const toggle = useRef<HTMLButtonElement>(null);
  useShortcut(shortcut, input, () => {
    if (compact) onOpenChange(true);
  });
  useEffect(() => {
    if (compact && open) input.current?.focus();
  }, [compact, open]);
  const close = (): void => {
    onOpenChange(false);
    toggle.current?.focus();
  };
  return (
    <>
      {compact ? (
        <SearchToggle
          open={open}
          toggle={toggle}
          onOpen={() => {
            onOpenChange(true);
          }}
        />
      ) : null}
      <SearchField
        offline={offline}
        showClose={compact && open}
        input={input}
        onSubmit={onSubmit}
        onEscape={() => {
          if (compact) close();
        }}
        onClose={close}
      />
    </>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
