// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/menu.tsx
// Responsibility:   Implements menu.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  cloneElement,
  isValidElement,
  useEffect,
  useId,
  useRef,
  useState,
  type KeyboardEvent,
  type ReactElement,
  type ReactNode,
  type Ref,
  type RefObject,
} from "react";
import { IconCheck } from "@nexus/design-icons/react";
import { cx, type BaseProps, type IconSlot, type Shortcut } from "../types.ts";
import { Kbd } from "./kbd.tsx";

export interface MenuItemData {
  id: string;
  label: string;
  description?: string;
  icon?: IconSlot;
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

export interface MenuProps extends BaseProps {
  /** Element wyzwalający (przycisk); menu dopisuje do niego atrybuty ARIA i obsługę kliknięcia. */
  trigger: ReactNode;
  items: readonly MenuEntry[];
  align?: "start" | "end";
  side?: "top" | "bottom";
  label?: string;
}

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

interface ItemRowProps {
  item: MenuItemData;
  index: number;
  active: boolean;
  register: (index: number, element: HTMLButtonElement | null) => void;
  onHover: (index: number) => void;
  onRun: (item: MenuItemData) => void;
}

function MenuItemAside({ item }: { item: MenuItemData }) {
  return (
    <span className="nx-menu__item-aside">
      {item.shortcut ? <Kbd keys={item.shortcut} /> : null}
      {item.checked ? (
        <span className="nx-menu__check">
          <IconCheck size={16} />
        </span>
      ) : null}
    </span>
  );
}

function MenuItemRow({ item, index, active, register, onHover, onRun }: ItemRowProps) {
  const radio = typeof item.checked === "boolean";
  return (
    <li role="none">
      <button
        type="button"
        ref={(element) => {
          if (index >= 0) register(index, element);
        }}
        role={radio ? "menuitemradio" : "menuitem"}
        className="nx-menu__item nx-focusable"
        aria-checked={radio ? item.checked : undefined}
        aria-disabled={item.disabled || undefined}
        disabled={item.disabled || undefined}
        data-destructive={item.destructive ? "" : undefined}
        data-active={active ? "true" : undefined}
        tabIndex={-1}
        onMouseEnter={() => {
          if (index >= 0) onHover(index);
        }}
        onClick={() => {
          onRun(item);
        }}
      >
        {item.icon ? <span className="nx-menu__item-icon">{item.icon}</span> : null}
        <span className="nx-menu__item-text">
          <span className="nx-menu__item-label">{item.label}</span>
          {item.description ? (
            <span className="nx-menu__item-description">{item.description}</span>
          ) : null}
        </span>
        <MenuItemAside item={item} />
      </button>
    </li>
  );
}

/** Funkcja zwraca indeks po przesunięciu o `delta` w liście zawijanej na końcach. */
function wrap(index: number, delta: number, length: number): number {
  return (index + delta + length) % length;
}

interface KeyContext {
  enabled: readonly MenuItemData[];
  active: number;
  setActive: (index: number) => void;
  setOpen: (open: boolean) => void;
  run: (item: MenuItemData) => void;
  focusTrigger: () => void;
}

/** Funkcja obsługuje klawiaturę otwartego menu: strzałki, Home, End, Enter, Spację, Esc, Tab i przejście po pierwszej
/** literze. */
function handleMenuKey(event: KeyboardEvent, ctx: KeyContext): void {
  if (event.key === "Tab") {
    ctx.setOpen(false);
    return;
  }
  const { enabled, active } = ctx;
  const activate = () => {
    const item = enabled[active];
    if (item) ctx.run(item);
  };
  const keys: Record<string, () => void> = {
    ArrowDown: () => {
      ctx.setActive(wrap(active, 1, enabled.length));
    },
    ArrowUp: () => {
      ctx.setActive(wrap(active, -1, enabled.length));
    },
    Home: () => {
      ctx.setActive(0);
    },
    End: () => {
      ctx.setActive(Math.max(0, enabled.length - 1));
    },
    Enter: activate,
    " ": activate,
    Escape: () => {
      ctx.setOpen(false);
      ctx.focusTrigger();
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
  if (found >= 0) ctx.setActive(found);
}

interface MenuController {
  open: boolean;
  setOpen: (open: boolean) => void;
  active: number;
  setActive: (index: number) => void;
  enabled: MenuItemData[];
  root: RefObject<HTMLDivElement | null>;
  triggerRef: RefObject<HTMLElement | null>;
  rows: RefObject<(HTMLButtonElement | null)[]>;
  run: (item: MenuItemData) => void;
  onKeyDown: (event: KeyboardEvent) => void;
}

/** Hook przechowuje stan menu: otwarcie, pozycję aktywną, fokus na pozycji i klawiaturę. */
function useMenuController(items: readonly MenuEntry[]): MenuController {
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const root = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLElement>(null);
  const rows = useRef<(HTMLButtonElement | null)[]>([]);
  const enabled = enabledItems(items);

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (event: MouseEvent) => {
      if (event.target instanceof Node && !root.current?.contains(event.target)) setOpen(false);
    };
    document.addEventListener("mousedown", onPointerDown);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
    };
  }, [open]);

  // Fokus idzie na aktywną pozycję: czytnik ekranu ogłasza ją, a nie wyzwalacz.
  useEffect(() => {
    if (open) rows.current[active]?.focus();
  }, [open, active]);

  const run = (item: MenuItemData) => {
    if (item.disabled) return;
    item.onSelect?.();
    setOpen(false);
    triggerRef.current?.focus();
  };

  const onKeyDown = (event: KeyboardEvent) => {
    if (!open) return;
    const focusTrigger = () => triggerRef.current?.focus();
    handleMenuKey(event, { enabled, active, setActive, setOpen, run, focusTrigger });
  };

  return { open, setOpen, active, setActive, enabled, root, triggerRef, rows, run, onKeyDown };
}

interface MenuListProps {
  id: string;
  label: string;
  items: readonly MenuEntry[];
  side: "top" | "bottom";
  align: "start" | "end";
  controller: MenuController;
}

function MenuList({ id, label, items, side, align, controller: c }: MenuListProps) {
  const renderRow = (item: MenuItemData) => {
    const index = c.enabled.indexOf(item);
    return (
      <MenuItemRow
        key={item.id}
        item={item}
        index={index}
        active={index === c.active && !item.disabled}
        register={(position, element) => {
          c.rows.current[position] = element;
        }}
        onHover={c.setActive}
        onRun={c.run}
      />
    );
  };
  return (
    <ul
      id={`${id}-menu`}
      role="menu"
      aria-label={label}
      className="nx-menu__list"
      data-side={side}
      data-align={align}
    >
      {items.map((entry, index) => {
        if (isItem(entry)) return renderRow(entry);
        if (entry.type === "separator") {
          return (
            <li
              key={`separator-${String(index)}`}
              role="separator"
              className="nx-menu__separator"
            />
          );
        }
        return (
          <li key={entry.label} role="none">
            <p className="nx-menu__group-label">{entry.label}</p>
            <ul role="group" aria-label={entry.label}>
              {entry.items.map(renderRow)}
            </ul>
          </li>
        );
      })}
    </ul>
  );
}

/**
 * Menu rozwijane: role `menu` i `menuitem`, fokus na pozycjach (strzałki, Home, End, litera),
 * Esc wraca na wyzwalacz, Tab zamyka menu.
 */
export function Menu({
  trigger,
  items,
  align = "start",
  side = "bottom",
  label = "Menu",
  className,
  ...rest
}: MenuProps) {
  const id = useId();
  const c = useMenuController(items);
  const wrappedTrigger = isValidElement(trigger)
    ? cloneElement(trigger as ReactElement<{ ref?: Ref<HTMLElement> } & Record<string, unknown>>, {
        ref: c.triggerRef,
        "aria-haspopup": "menu",
        "aria-expanded": c.open,
        "aria-controls": c.open ? `${id}-menu` : undefined,
        onClick: () => {
          c.setOpen(!c.open);
          c.setActive(0);
        },
      })
    : trigger;
  return (
    <div ref={c.root} className={cx("nx-menu", className)} onKeyDown={c.onKeyDown} {...rest}>
      {wrappedTrigger}
      {c.open ? (
        <MenuList id={id} label={label} items={items} side={side} align={align} controller={c} />
      ) : null}
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
