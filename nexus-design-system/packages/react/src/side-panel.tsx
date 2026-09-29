import {
  useRef,
  type CSSProperties,
  type KeyboardEvent,
  type PointerEvent,
  type ReactNode,
} from 'react';
import { flag } from './shared.ts';

const RESIZE_STEP = 16;

export interface SidePanelProps {
  readonly heading: string;
  readonly open: boolean;
  readonly width: number;
  readonly minWidth?: number;
  readonly maxWidth?: number;
  readonly onResize: (width: number) => void;
  readonly onClose: () => void;
  readonly actions?: ReactNode;
  readonly children?: ReactNode;
}

/** Panel boczny z regulacją szerokości (przeciąganie lub strzałki na uchwycie — role="separator"). */
export function SidePanel({
  heading,
  open,
  width,
  minWidth = 280,
  maxWidth = 640,
  onResize,
  onClose,
  actions,
  children,
}: SidePanelProps) {
  const widthRef = useRef(width);
  widthRef.current = width;

  const setWidth = (next: number) => {
    const clamped = Math.round(Math.min(Math.max(next, minWidth), maxWidth));
    if (clamped === widthRef.current) return;
    widthRef.current = clamped;
    onResize(clamped);
  };

  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    // Panel jest przy prawej krawędzi: strzałka w lewo poszerza, w prawo zwęża.
    switch (event.key) {
      case 'ArrowLeft':
        setWidth(widthRef.current + RESIZE_STEP);
        break;
      case 'ArrowRight':
        setWidth(widthRef.current - RESIZE_STEP);
        break;
      case 'Home':
        setWidth(minWidth);
        break;
      case 'End':
        setWidth(maxWidth);
        break;
      default:
        return;
    }
    event.preventDefault();
  };

  const onPointerDown = (event: PointerEvent<HTMLButtonElement>) => {
    const handle = event.currentTarget;
    handle.setPointerCapture(event.pointerId);
    const startX = event.clientX;
    const startWidth = widthRef.current;
    const onMove = (move: globalThis.PointerEvent) =>
      setWidth(startWidth + (startX - move.clientX));
    const onUp = () => {
      handle.removeEventListener('pointermove', onMove);
      handle.removeEventListener('pointerup', onUp);
    };
    handle.addEventListener('pointermove', onMove);
    handle.addEventListener('pointerup', onUp);
  };

  return (
    <aside
      className="nx-side-panel nx-control"
      data-open={flag(open)}
      inert={!open}
      aria-label={heading}
      style={{ '--nx-side-panel-width': `${width}px` } as CSSProperties}
    >
      <button
        className="nx-side-panel__resizer"
        type="button"
        role="separator"
        aria-orientation="vertical"
        aria-label="Zmień szerokość panelu"
        aria-valuemin={minWidth}
        aria-valuemax={maxWidth}
        aria-valuenow={width}
        onKeyDown={onKeyDown}
        onPointerDown={onPointerDown}
      />
      <header className="nx-side-panel__header">
        <h2 className="nx-side-panel__title">{heading}</h2>
        {actions}
        <button
          className="nx-button"
          data-variant="ghost"
          data-size="small"
          data-icon-only=""
          type="button"
          aria-label="Zamknij panel"
          onClick={onClose}
        >
          <svg viewBox="0 0 16 16" aria-hidden="true">
            <path
              d="M4 4l8 8M12 4l-8 8"
              stroke="currentColor"
              strokeWidth="1.6"
              strokeLinecap="round"
            />
          </svg>
        </button>
      </header>
      <div className="nx-side-panel__content">{children}</div>
    </aside>
  );
}
