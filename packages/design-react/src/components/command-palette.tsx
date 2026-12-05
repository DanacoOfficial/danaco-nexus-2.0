// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/command-palette.tsx
// Responsibility:   Implements command-palette.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
  type KeyboardEvent,
  type RefObject,
} from "react";
import { IconAiSparkle, IconSearch } from "@nexus/design-icons/react";
import { useDialogElement } from "../hooks/use-dialog-element.ts";
import { cx } from "../types.ts";
import { Badge } from "./badge.tsx";
import type {
  CommandGroup,
  CommandItem,
  CommandMode,
  CommandPaletteProps,
} from "./command-palette-types.ts";
import { Footer, groupItems, Results } from "./command-palette-results.tsx";
import { EmptyState } from "./empty-state.tsx";
import { Spinner } from "./progress.tsx";

export type {
  CommandGroup,
  CommandItem,
  CommandMode,
  CommandPaletteProps,
  CommandRunOptions,
} from "./command-palette-types.ts";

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

interface PaletteKeyContext {
  props: CommandPaletteProps;
  count: number;
  setActive: (update: (index: number) => number) => void;
  activate: (sideBySide: boolean) => void;
}

function handleEnter(event: KeyboardEvent, ctx: PaletteKeyContext): void {
  event.preventDefault();
  if (event.ctrlKey || event.metaKey) {
    ctx.props.onAskAssistant(ctx.props.query);
    ctx.props.onOpenChange(false);
  } else {
    ctx.activate(event.shiftKey);
  }
}

function moveActive(event: KeyboardEvent, ctx: PaletteKeyContext): void {
  event.preventDefault();
  const delta = event.key === "ArrowDown" ? 1 : -1;
  ctx.setActive((index) => (ctx.count ? (index + delta + ctx.count) % ctx.count : 0));
}

/** Klawiatura palety: strzałki, Enter (Shift: obok, Ctrl: zapytaj asystenta), Tab zmienia tryb, Backspace go zdejmuje. */
function handlePaletteKey(event: KeyboardEvent, ctx: PaletteKeyContext): void {
  const { mode, query, onModeChange } = ctx.props;
  if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    moveActive(event, ctx);
  } else if (event.key === "Enter") {
    handleEnter(event, ctx);
  } else if (event.key === "Tab") {
    event.preventDefault();
    onModeChange(MODE_ORDER[(MODE_ORDER.indexOf(mode) + 1) % MODE_ORDER.length] ?? "all");
  } else if (event.key === "Backspace" && !query && mode !== "all") {
    onModeChange("all");
  }
}

interface PaletteState {
  groups: [CommandGroup, CommandItem[]][];
  flat: CommandItem[];
  active: number;
  setActive: (index: number) => void;
  selected: CommandItem | undefined;
  input: RefObject<HTMLInputElement | null>;
  run: (item: CommandItem | undefined, sideBySide: boolean) => void;
  onQueryInput: (value: string) => void;
  onKeyDown: (event: KeyboardEvent) => void;
}

/** Hook przechowuje stan palety: pozycję aktywną, uruchamianie pozycji, tryby z przedrostków i klawiaturę. */
function usePalette(props: CommandPaletteProps): PaletteState {
  const { open, onOpenChange, mode, onModeChange, query, onQueryChange, items } = props;
  const input = useRef<HTMLInputElement>(null);
  const [active, setActive] = useState(0);

  useEffect(() => {
    if (open) input.current?.focus();
  }, [open]);
  useEffect(() => {
    setActive(0);
  }, [query, mode, items.length]);

  const groups = useMemo(() => groupItems(items), [items]);
  const flat = useMemo(() => groups.flatMap(([, list]) => list), [groups]);

  const run = (item: CommandItem | undefined, sideBySide: boolean) => {
    if (!item) return;
    item.onRun(sideBySide && item.sideBySide ? { sideBySide: true } : {});
    onOpenChange(false);
  };

  const onQueryInput = (value: string) => {
    const prefixed = MODE_PREFIX[value.slice(0, 1)];
    if (prefixed && mode === "all") {
      onModeChange(prefixed);
      onQueryChange(value.slice(1));
      return;
    }
    onQueryChange(value);
  };

  const onKeyDown = (event: KeyboardEvent) => {
    handlePaletteKey(event, {
      props,
      count: flat.length,
      setActive,
      activate: (sideBySide) => {
        run(flat[active], sideBySide);
      },
    });
  };

  return {
    groups,
    flat,
    active,
    setActive,
    selected: flat[active],
    input,
    run,
    onQueryInput,
    onKeyDown,
  };
}

interface SearchBarProps {
  id: string;
  props: CommandPaletteProps;
  state: PaletteState;
}

function SearchBar({ id, props, state }: SearchBarProps) {
  const { mode, query, loading = false, semantic = false, onSemanticChange } = props;
  return (
    <div className="nx-command-palette__search">
      <span className="nx-command-palette__search-icon">
        {loading ? <Spinner size="md" tone="ai" /> : <IconSearch size={20} />}
      </span>
      {mode === "all" ? null : <Badge tone="accent">{MODE_LABEL[mode]}</Badge>}
      <input
        ref={state.input}
        type="text"
        role="combobox"
        className="nx-command-palette__input"
        aria-expanded="true"
        aria-controls={`${id}-list`}
        aria-activedescendant={state.selected ? `${id}-${state.selected.id}` : undefined}
        aria-label="Szukaj poleceń, plików i rozmów"
        autoComplete="off"
        value={query}
        placeholder="Szukaj albo wpisz polecenie"
        onChange={(event) => {
          state.onQueryInput(event.target.value);
        }}
        onKeyDown={state.onKeyDown}
      />
      {onSemanticChange ? (
        <button
          type="button"
          role="switch"
          className="nx-command-palette__semantic nx-focusable"
          aria-checked={semantic}
          onClick={() => {
            onSemanticChange(!semantic);
          }}
        >
          <IconAiSparkle size={14} />
          Po znaczeniu
        </button>
      ) : null}
    </div>
  );
}

interface ResultListProps {
  id: string;
  query: string;
  emptyDescription: string;
  onAskAssistant: (query: string) => void;
  state: PaletteState;
}

function ResultList({ id, query, emptyDescription, onAskAssistant, state }: ResultListProps) {
  return (
    <ul id={`${id}-list`} role="listbox" aria-label="Wyniki" className="nx-command-palette__list">
      {state.flat.length === 0 ? (
        <li>
          <EmptyState
            variant="no-results"
            title={query ? `Nic nie pasuje do „${query}”` : "Zacznij pisać"}
            description={emptyDescription}
            aiAction={{
              label: "Zapytaj asystenta",
              onSelect: () => {
                onAskAssistant(query);
              },
            }}
          />
        </li>
      ) : null}
      <Results
        id={id}
        groups={state.groups}
        flat={state.flat}
        active={state.active}
        onActive={state.setActive}
        onRun={state.run}
      />
    </ul>
  );
}

/** Komponent jest paletą poleceń (Ctrl K): comboboxem z listboxem, grupami, trybami `>` `@` `#` `?` i podglądem
/** pozycji. */
export function CommandPalette(props: CommandPaletteProps) {
  const { open, onOpenChange, query, onAskAssistant, showPreview = true, className } = props;
  const {
    emptyDescription = "Możesz przekazać to zapytanie asystentowi – trafi do pola wiadomości.",
  } = props;
  const id = useId();
  const dialog = useDialogElement(open);
  const state = usePalette(props);
  const { selected, flat } = state;

  return (
    <dialog
      ref={dialog}
      className={cx("nx-command-palette", className)}
      data-testid={props["data-testid"]}
      aria-label="Paleta poleceń"
      onCancel={(event) => {
        event.preventDefault();
        onOpenChange(false);
      }}
      onClick={(event) => {
        if (event.target === dialog.current) onOpenChange(false);
      }}
    >
      <div className="nx-command-palette__panel">
        <SearchBar id={id} props={props} state={state} />
        <div className="nx-command-palette__body">
          <ResultList
            id={id}
            query={query}
            emptyDescription={emptyDescription}
            onAskAssistant={onAskAssistant}
            state={state}
          />
          {showPreview && selected?.preview ? (
            <aside className="nx-command-palette__preview" aria-label="Podgląd pozycji">
              {selected.preview()}
            </aside>
          ) : null}
        </div>
        <Footer sideBySide={flat.some((item) => item.sideBySide)} />
      </div>
    </dialog>
  );
}

/** Hook rejestruje skrót Ctrl K albo ⌘K, który otwiera paletę. */
export function useCommandPaletteShortcut(onOpen: () => void): void {
  useEffect(() => {
    const onKeyDown = (event: globalThis.KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        onOpen();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [onOpen]);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
