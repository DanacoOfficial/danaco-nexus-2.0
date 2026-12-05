// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/tabs.tsx
// Responsibility:   Implements tabs.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useId, useRef, type KeyboardEvent, type ReactNode } from "react";
import { cx, type BaseProps, type IconSlot } from "../types.ts";
import { Badge } from "./badge.tsx";

export interface TabItem<V extends string> {
  value: V;
  label: string;
  count?: number;
  icon?: IconSlot;
  disabled?: boolean;
}

export interface TabsProps<V extends string> extends BaseProps {
  label: string;
  items: readonly TabItem<V>[];
  value: V;
  onChange: (value: V) => void;
  /** `automatic` aktywuje zakładkę przy fokusie (treść lokalna), `manual` dopiero Enterem (treść z serwera). */
  activation?: "automatic" | "manual";
  children?: ReactNode;
}

interface TabButtonProps<V extends string> {
  id: string;
  item: TabItem<V>;
  selected: boolean;
  /** Panel istnieje tylko dla zakładki aktywnej i tylko wtedy, gdy ma treść. */
  hasPanel: boolean;
  onSelect: (value: V) => void;
  onKeyDown: (event: KeyboardEvent, item: TabItem<V>) => void;
}

function TabButton<V extends string>({
  id,
  item,
  selected,
  hasPanel,
  onSelect,
  onKeyDown,
}: TabButtonProps<V>) {
  return (
    <button
      id={`${id}-${item.value}`}
      type="button"
      role="tab"
      className="nx-tabs__tab nx-focusable nx-transition"
      aria-selected={selected}
      aria-controls={selected && hasPanel ? `${id}-${item.value}-panel` : undefined}
      tabIndex={selected ? 0 : -1}
      disabled={item.disabled || undefined}
      onClick={() => {
        onSelect(item.value);
      }}
      onKeyDown={(event) => {
        onKeyDown(event, item);
      }}
    >
      {item.icon}
      {item.label}
      {item.count === undefined ? null : (
        <Badge tone={selected ? "accent" : "neutral"}>{item.count}</Badge>
      )}
    </button>
  );
}

/** Komponent renderuje zakładki według wzorca WAI-ARIA tablist, tab i tabpanel. */
export function Tabs<V extends string>({
  label,
  items,
  value,
  onChange,
  activation = "automatic",
  className,
  children,
  ...rest
}: TabsProps<V>) {
  const id = useId();
  const list = useRef<HTMLDivElement>(null);

  const move = (direction: 1 | -1) => {
    const enabled = items.filter((item) => !item.disabled);
    const current = enabled.findIndex((item) => item.value === value);
    const next = enabled[(current + direction + enabled.length) % enabled.length];
    if (!next) return;
    list.current?.querySelector<HTMLButtonElement>(`[id="${id}-${next.value}"]`)?.focus();
    if (activation === "automatic") onChange(next.value);
  };

  const onKeyDown = (event: KeyboardEvent, item: TabItem<V>) => {
    if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      event.preventDefault();
      move(event.key === "ArrowRight" ? 1 : -1);
    } else if (activation === "manual" && (event.key === "Enter" || event.key === " ")) {
      event.preventDefault();
      onChange(item.value);
    }
  };

  return (
    <div className={cx("nx-tabs", className)} {...rest}>
      <div ref={list} role="tablist" aria-label={label} className="nx-tabs__list">
        {items.map((item) => (
          <TabButton
            key={item.value}
            id={id}
            item={item}
            selected={item.value === value}
            hasPanel={Boolean(children)}
            onSelect={onChange}
            onKeyDown={onKeyDown}
          />
        ))}
      </div>
      {children ? (
        <div
          id={`${id}-${value}-panel`}
          role="tabpanel"
          aria-labelledby={`${id}-${value}`}
          tabIndex={0}
        >
          {children}
        </div>
      ) : null}
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
