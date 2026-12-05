// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/select.tsx
// Responsibility:   Implements select.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
  type CSSProperties,
  type KeyboardEvent,
  type Ref,
  type RefObject,
} from "react";
import { IconCheck, IconChevronDown } from "@nexus/design-icons/react";
import type { BaseProps, IconSlot } from "../types.ts";
import { describedBy, Field } from "./field.tsx";
import { handleSelectKey } from "./select-keys.ts";

export interface SelectOption<V extends string> {
  value: V;
  label: string;
  description?: string;
  icon?: IconSlot;
  disabled?: boolean;
}

export interface SelectProps<V extends string> extends BaseProps {
  label: string;
  value: V | null;
  onChange: (value: V) => void;
  options: readonly SelectOption<V>[];
  placeholder?: string;
  description?: string;
  error?: string;
  size?: "sm" | "md" | "lg";
  disabled?: boolean;
  hideLabel?: boolean;
}

/** Miejsce w pikselach, którego lista potrzebuje, żeby otworzyć się pod polem. */
const ROOM_FOR_LIST = 220;
const MIN_LIST_HEIGHT = 96;
const EDGE_MARGIN = 8;

interface Placement {
  above: boolean;
  maxHeight: number | null;
}

/** Funkcja zwraca granice najbliższego przodka przycinającego zawartość albo okna. */
function clippingBounds(element: HTMLElement): { top: number; bottom: number } {
  for (let node = element.parentElement; node; node = node.parentElement) {
    const overflow = getComputedStyle(node).overflowY;
    if (overflow === "auto" || overflow === "scroll" || overflow === "hidden") {
      const box = node.getBoundingClientRect();
      return { top: Math.max(0, box.top), bottom: Math.min(window.innerHeight, box.bottom) };
    }
  }
  return { top: 0, bottom: window.innerHeight };
}

/** Lista otwiera się nad polem, gdy pod nim brakuje miejsca, a nad nim jest go więcej. */
function usePlacement(open: boolean, trigger: RefObject<HTMLButtonElement | null>): Placement {
  const [placement, setPlacement] = useState<Placement>({ above: false, maxHeight: null });
  useLayoutEffect(() => {
    const element = trigger.current;
    if (!open || !element) return;
    const box = element.getBoundingClientRect();
    const bounds = clippingBounds(element);
    const below = bounds.bottom - box.bottom - EDGE_MARGIN;
    const above = box.top - bounds.top - EDGE_MARGIN;
    const placeAbove = below < ROOM_FOR_LIST && above > below;
    setPlacement({
      above: placeAbove,
      maxHeight: Math.max(MIN_LIST_HEIGHT, placeAbove ? above : below),
    });
  }, [open, trigger]);
  return placement;
}

/** Zamyka listę po kliknięciu poza kontenerem. */
function useDismissOutside(
  open: boolean,
  root: RefObject<HTMLElement | null>,
  close: () => void,
): void {
  useEffect(() => {
    if (!open) return;
    const onPointerDown = (event: MouseEvent) => {
      if (event.target instanceof Node && !root.current?.contains(event.target)) close();
    };
    document.addEventListener("mousedown", onPointerDown);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
    };
  }, [open, root, close]);
}

interface ListboxProps<V extends string> {
  id: string;
  label: string;
  options: readonly SelectOption<V>[];
  value: V | null;
  active: number;
  placement: Placement;
  onActive: (index: number) => void;
  onChoose: (index: number) => void;
}

function SelectListbox<V extends string>({
  id,
  label,
  options,
  value,
  active,
  placement,
  onActive,
  onChoose,
}: ListboxProps<V>) {
  const style =
    placement.maxHeight === null
      ? undefined
      : ({ "--nx-select-max-height": `${String(placement.maxHeight)}px` } as CSSProperties);
  return (
    <ul
      id={`${id}-listbox`}
      role="listbox"
      aria-label={label}
      tabIndex={-1}
      className="nx-select__listbox"
      data-placement={placement.above ? "top" : "bottom"}
      style={style}
    >
      {options.map((option, index) => (
        <li
          key={option.value}
          id={`${id}-option-${String(index)}`}
          role="option"
          className="nx-select__option"
          aria-selected={option.value === value}
          aria-disabled={option.disabled || undefined}
          data-active={index === active && !option.disabled ? "true" : undefined}
          onMouseEnter={() => {
            if (!option.disabled) onActive(index);
          }}
          onMouseDown={(event) => {
            event.preventDefault();
          }}
          onClick={() => {
            onChoose(index);
          }}
        >
          {option.icon ? <span className="nx-select__option-icon">{option.icon}</span> : null}
          <span className="nx-select__option-text">
            <span className="nx-select__option-label">{option.label}</span>
            {option.description ? (
              <span className="nx-select__option-description">{option.description}</span>
            ) : null}
          </span>
          {option.value === value ? (
            <span className="nx-select__check">
              <IconCheck size={16} />
            </span>
          ) : null}
        </li>
      ))}
    </ul>
  );
}

interface TriggerProps {
  ref: Ref<HTMLButtonElement>;
  id: string;
  size: "sm" | "md" | "lg";
  open: boolean;
  active: number;
  invalid: boolean;
  describedBy: string | undefined;
  disabled: boolean;
  text: string;
  isPlaceholder: boolean;
  onToggle: () => void;
  onKeyDown: (event: KeyboardEvent) => void;
}

function SelectTrigger({
  ref,
  id,
  size,
  open,
  active,
  invalid,
  describedBy,
  disabled,
  text,
  isPlaceholder,
  onToggle,
  onKeyDown,
}: TriggerProps) {
  return (
    <button
      ref={ref}
      type="button"
      id={id}
      role="combobox"
      className="nx-select__trigger nx-focusable nx-transition"
      data-size={size}
      aria-labelledby={`${id}-label`}
      aria-expanded={open}
      aria-haspopup="listbox"
      aria-controls={open ? `${id}-listbox` : undefined}
      aria-activedescendant={open ? `${id}-option-${String(active)}` : undefined}
      aria-invalid={invalid ? true : undefined}
      aria-describedby={describedBy}
      disabled={disabled || undefined}
      onClick={onToggle}
      onKeyDown={onKeyDown}
    >
      <span className="nx-select__value" data-placeholder={isPlaceholder ? "" : undefined}>
        {text}
      </span>
      <span className="nx-select__chevron">
        <IconChevronDown size={16} />
      </span>
    </button>
  );
}

interface SelectController<V extends string> {
  open: boolean;
  setOpen: (open: boolean) => void;
  active: number;
  setActive: (index: number) => void;
  root: RefObject<HTMLDivElement | null>;
  trigger: RefObject<HTMLButtonElement | null>;
  placement: Placement;
  choose: (index: number) => void;
  onKeyDown: (event: KeyboardEvent) => void;
  selected: SelectOption<V> | undefined;
}

/** Hook przechowuje stan listy: otwarcie, pozycję aktywną, wybór i klawiaturę. */
function useSelectController<V extends string>(
  options: readonly SelectOption<V>[],
  value: V | null,
  disabled: boolean,
  onChange: (value: V) => void,
): SelectController<V> {
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(
    Math.max(
      0,
      options.findIndex((o) => o.value === value),
    ),
  );
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const placement = usePlacement(open, trigger);
  useDismissOutside(open, root, () => {
    setOpen(false);
  });

  const choose = (index: number) => {
    const option = options[index];
    if (!option || option.disabled) return;
    onChange(option.value);
    setOpen(false);
    trigger.current?.focus();
  };
  const onKeyDown = (event: KeyboardEvent) => {
    const focusTrigger = () => trigger.current?.focus();
    handleSelectKey(event, {
      open,
      disabled,
      options,
      active,
      setOpen,
      setActive,
      choose,
      focusTrigger,
    });
  };
  const selected = options.find((option) => option.value === value);
  return {
    open,
    setOpen,
    active,
    setActive,
    root,
    trigger,
    placement,
    choose,
    onKeyDown,
    selected,
  };
}

/** Komponent jest listą wyboru według wzorca WAI-ARIA combobox + listbox, bez elementu natywnego. */
export function Select<V extends string>({
  label,
  value,
  onChange,
  options,
  placeholder = "Wybierz",
  description,
  error,
  size = "md",
  disabled = false,
  hideLabel,
  className,
  ...rest
}: SelectProps<V>) {
  const id = useId();
  const c = useSelectController(options, value, disabled, onChange);
  return (
    <Field
      id={id}
      label={label}
      hideLabel={hideLabel}
      description={description}
      error={error}
      className={className}
    >
      <div ref={c.root} className="nx-select" {...rest}>
        <SelectTrigger
          ref={c.trigger}
          id={id}
          size={size}
          open={c.open}
          active={c.active}
          invalid={Boolean(error)}
          describedBy={describedBy(id, description, error)}
          disabled={disabled}
          text={c.selected?.label ?? placeholder}
          isPlaceholder={!c.selected}
          onToggle={() => {
            c.setOpen(!c.open);
          }}
          onKeyDown={c.onKeyDown}
        />
        {c.open ? (
          <SelectListbox
            id={id}
            label={label}
            options={options}
            value={value}
            active={c.active}
            placement={c.placement}
            onActive={c.setActive}
            onChoose={c.choose}
          />
        ) : null}
      </div>
    </Field>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
