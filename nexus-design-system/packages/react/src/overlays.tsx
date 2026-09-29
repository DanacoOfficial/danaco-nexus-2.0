import {
  forwardRef,
  useCallback,
  useEffect,
  useId,
  useImperativeHandle,
  useRef,
  useState,
  type KeyboardEvent,
  type ReactNode,
} from 'react';
import { flag, moveIndex } from './shared.ts';

export interface DialogProps {
  readonly heading: string;
  readonly open: boolean;
  /** Wywoływane po zamknięciu (Esc, `form method="dialog"`) z wartością przycisku zamykającego. */
  readonly onClose: (returnValue: string) => void;
  readonly actions?: ReactNode;
  readonly children?: ReactNode;
}

/** Dialog modalny na natywnym <dialog>: top layer, pułapka fokusu, zamknięcie klawiszem Esc. */
export function Dialog({ heading, open, onClose, actions, children }: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  useEffect(() => {
    const dialog = ref.current as HTMLDialogElement;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);
  return (
    <dialog
      ref={ref}
      className="nx-dialog nx-control"
      aria-labelledby={titleId}
      onClose={(event) => onClose(event.currentTarget.returnValue)}
    >
      <div className="nx-dialog__header">
        <h2 id={titleId} className="nx-dialog__title">
          {heading}
        </h2>
      </div>
      <div className="nx-dialog__body">{children}</div>
      <div className="nx-dialog__actions">{actions}</div>
    </dialog>
  );
}

export interface MenuItemDefinition {
  readonly value: string;
  readonly label: string;
  readonly shortcut?: string;
  readonly disabled?: boolean;
  readonly danger?: boolean;
}

export interface MenuHandle {
  openAt(anchor: HTMLElement | { x: number; y: number }): void;
  close(): void;
  readonly isOpen: boolean;
}

export interface MenuProps {
  readonly label: string;
  readonly items: readonly MenuItemDefinition[];
  readonly onSelect: (value: string) => void;
}

/**
 * Menu kontekstowe (wzorzec ARIA „menu”): popover w top layer. Sterowane uchwytem (`ref.openAt`),
 * bo otwiera je zdarzenie spoza drzewa React (prawy przycisk, skrót klawiszowy).
 */
export const Menu = forwardRef<MenuHandle, MenuProps>(function Menu(
  { label, items, onSelect },
  handle,
) {
  const surface = useRef<HTMLDivElement>(null);
  const itemRefs = useRef<(HTMLButtonElement | null)[]>([]);
  const returnFocus = useRef<HTMLElement | null>(null);

  const enabledIndexes = items.flatMap((item, index) => (item.disabled ? [] : [index]));
  const focusIndex = (index: number | undefined) => {
    if (index !== undefined) itemRefs.current[index]?.focus();
  };
  const activeIndex = () =>
    itemRefs.current.findIndex((element) => element === document.activeElement);

  const close = useCallback(() => {
    const element = surface.current as HTMLDivElement;
    if (element.matches(':popover-open')) element.hidePopover();
    returnFocus.current?.focus();
    returnFocus.current = null;
  }, []);

  useImperativeHandle(
    handle,
    () => ({
      openAt(anchor) {
        const element = surface.current as HTMLDivElement;
        const point =
          anchor instanceof HTMLElement
            ? {
                x: anchor.getBoundingClientRect().left,
                y: anchor.getBoundingClientRect().bottom + 4,
              }
            : anchor;
        returnFocus.current =
          anchor instanceof HTMLElement ? anchor : (document.activeElement as HTMLElement | null);
        element.style.left = `${point.x}px`;
        element.style.top = `${point.y}px`;
        element.showPopover();
        focusIndex(enabledIndexes[0]);
      },
      close,
      get isOpen() {
        return (surface.current as HTMLDivElement).matches(':popover-open');
      },
    }),
    [close, enabledIndexes],
  );

  const select = (item: MenuItemDefinition) => {
    if (item.disabled) return;
    onSelect(item.value);
    close();
  };

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const active = activeIndex();
    if (event.key === 'Escape' || event.key === 'Tab') {
      event.preventDefault();
      close();
      return;
    }
    const activeItem = items[active];
    if ((event.key === 'Enter' || event.key === ' ') && activeItem) {
      event.preventDefault();
      select(activeItem);
      return;
    }
    const position = moveIndex(enabledIndexes.indexOf(active), event.key, enabledIndexes.length);
    if (position !== undefined) {
      event.preventDefault();
      focusIndex(enabledIndexes[position]);
    }
  };

  return (
    <div
      ref={surface}
      className="nx-menu nx-control"
      popover="auto"
      role="menu"
      aria-label={label}
      style={{ position: 'fixed', inset: 'auto' }}
      onKeyDown={onKeyDown}
    >
      {items.map((item, index) => (
        <button
          key={item.value}
          ref={(element) => {
            itemRefs.current[index] = element;
          }}
          className="nx-menu__item nx-control"
          type="button"
          role="menuitem"
          tabIndex={-1}
          aria-disabled={item.disabled ? 'true' : 'false'}
          data-danger={flag(item.danger)}
          onClick={() => select(item)}
        >
          {item.label}
          {item.shortcut ? <span className="nx-menu__shortcut">{item.shortcut}</span> : null}
        </button>
      ))}
    </div>
  );
});

export interface TabDefinition {
  readonly id: string;
  readonly label: string;
}

export interface TabsProps {
  readonly label: string;
  readonly tabs: readonly TabDefinition[];
  readonly selected: string;
  readonly onChange: (id: string) => void;
  readonly children: (id: string) => ReactNode;
}

/** Karty (wzorzec ARIA „tabs”, aktywacja automatyczna). Treść panelu: funkcja `children(id)`. */
export function Tabs({ label, tabs, selected, onChange, children }: TabsProps) {
  const current = tabs.some((tab) => tab.id === selected) ? selected : (tabs[0]?.id ?? '');
  const [entering, setEntering] = useState(false);
  const refs = useRef(new Map<string, HTMLButtonElement>());
  const choose = (id: string, focus: boolean) => {
    if (id === current) return;
    setEntering(true);
    onChange(id);
    if (focus) refs.current.get(id)?.focus();
  };
  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const index = moveIndex(
      tabs.findIndex((tab) => tab.id === current),
      event.key,
      tabs.length,
    );
    const target = index === undefined ? undefined : tabs[index];
    if (target) {
      event.preventDefault();
      choose(target.id, true);
    }
  };
  return (
    <div className="nx-tabs nx-control">
      <div className="nx-tabs__list" role="tablist" aria-label={label} onKeyDown={onKeyDown}>
        {tabs.map((tab) => (
          <button
            key={tab.id}
            ref={(element) => {
              if (element) refs.current.set(tab.id, element);
            }}
            id={`tab-${tab.id}`}
            className="nx-tabs__tab"
            type="button"
            role="tab"
            aria-selected={tab.id === current ? 'true' : 'false'}
            aria-controls={`panel-${tab.id}`}
            tabIndex={tab.id === current ? 0 : -1}
            onClick={() => choose(tab.id, false)}
          >
            {tab.label}
          </button>
        ))}
      </div>
      <div
        key={current}
        id={`panel-${current}`}
        className="nx-tabs__panel"
        role="tabpanel"
        aria-labelledby={`tab-${current}`}
        tabIndex={0}
        data-entering={flag(entering)}
      >
        {children(current)}
      </div>
    </div>
  );
}
