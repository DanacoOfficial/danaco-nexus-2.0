// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/sheet.tsx
// Responsibility:   Implements sheet.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useId, type ReactNode } from "react";
import { IconClose } from "@nexus/design-icons/react";
import { useDialogElement } from "../hooks/use-dialog-element.ts";
import { cx, type BaseProps } from "../types.ts";
import { IconButton } from "./button.tsx";
import type { CSSProperties } from "react";

export type SheetSide = "right" | "left" | "bottom";

export interface SheetProps extends BaseProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  side?: SheetSide;
  /** Pole zawiera szerokość panelu bocznego jako wartość CSS, na przykład `var(--nx-layout-panel-wide)`. */
  width?: string;
  footer?: ReactNode;
  children?: ReactNode;
}

/** Komponent jest panelem wysuwanym (szufladą) na natywnym `<dialog>`. */
export function Sheet({
  open,
  onOpenChange,
  title,
  side = "right",
  width,
  footer,
  className,
  children,
  ...rest
}: SheetProps) {
  const id = useId();
  const dialog = useDialogElement(open);
  return (
    <dialog
      ref={dialog}
      className={cx("nx-sheet", className)}
      data-side={side}
      aria-labelledby={`${id}-title`}
      style={width ? ({ "--nx-sheet-width": width } as CSSProperties) : undefined}
      onCancel={(event) => {
        event.preventDefault();
        onOpenChange(false);
      }}
      onClick={(event) => {
        if (event.target === dialog.current) onOpenChange(false);
      }}
      {...rest}
    >
      <div className="nx-sheet__panel">
        <div className="nx-sheet__header">
          <h2 id={`${id}-title`} className="nx-sheet__title">
            {title}
          </h2>
          <IconButton
            icon={<IconClose size={16} />}
            label="Zamknij panel"
            size="sm"
            onClick={() => {
              onOpenChange(false);
            }}
          />
        </div>
        <div className="nx-sheet__body">{children}</div>
        {footer ? <div className="nx-sheet__footer">{footer}</div> : null}
      </div>
    </dialog>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
