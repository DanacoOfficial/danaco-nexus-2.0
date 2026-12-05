// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/dialog.tsx
// Responsibility:   Implements dialog.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useId, useState, type DialogHTMLAttributes, type ReactNode, type RefObject } from "react";
import { IconClose } from "@nexus/design-icons/react";
import { useDialogElement } from "../hooks/use-dialog-element.ts";
import { cx, type BaseProps } from "../types.ts";
import { Button, IconButton } from "./button.tsx";
import { TextField } from "./text-field.tsx";

export type DialogVariant = "confirm" | "form" | "destructive" | "preview";

export interface DialogProps extends BaseProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  variant?: DialogVariant;
  title: string;
  description?: ReactNode;
  icon?: ReactNode;
  confirmLabel?: string;
  cancelLabel?: string;
  onConfirm?: () => void | Promise<void>;
  /** Wymusza wpisanie słowa przed potwierdzeniem, na przykład „usuń”. */
  confirmPhrase?: string;
  /** Formularz ze zmianami: kliknięcie w zasłonę nie zamyka okna. */
  dirty?: boolean;
  footerHint?: ReactNode;
  children?: ReactNode;
}

interface FooterProps {
  variant: DialogVariant;
  confirmLabel: string;
  cancelLabel: string;
  hint: ReactNode;
  blockedReason: string | undefined;
  onCancel: () => void;
  onConfirm: () => void | Promise<void>;
}

function DialogFooter({
  variant,
  confirmLabel,
  cancelLabel,
  hint,
  blockedReason,
  onCancel,
  onConfirm,
}: FooterProps) {
  const [sending, setSending] = useState(false);
  const confirm = () => {
    const result = onConfirm();
    if (result instanceof Promise) {
      setSending(true);
      void result.finally(() => {
        setSending(false);
      });
    }
  };
  return (
    <div className="nx-dialog__footer">
      <span className="nx-dialog__hint">{hint}</span>
      <span className="nx-dialog__actions">
        <Button
          variant="secondary"
          onClick={onCancel}
          disabled={sending}
          data-autofocus={variant === "destructive" ? "" : undefined}
        >
          {cancelLabel}
        </Button>
        <Button
          variant={variant === "destructive" ? "danger" : "primary"}
          onClick={confirm}
          loading={sending}
          disabled={blockedReason !== undefined}
          {...(blockedReason ? { disabledReason: blockedReason } : {})}
          data-autofocus={variant === "confirm" ? "" : undefined}
        >
          {confirmLabel}
        </Button>
      </span>
    </div>
  );
}

interface HeaderProps {
  id: string;
  title: string;
  icon: ReactNode;
  onClose: () => void;
}

function DialogHeader({ id, title, icon, onClose }: HeaderProps) {
  return (
    <div className="nx-dialog__header">
      <div className="nx-dialog__heading">
        {icon ? <span className="nx-dialog__icon">{icon}</span> : null}
        <h2 id={`${id}-title`} className="nx-dialog__title">
          {title}
        </h2>
      </div>
      <IconButton icon={<IconClose size={16} />} label="Zamknij" size="sm" onClick={onClose} />
    </div>
  );
}

interface BodyProps {
  id: string;
  description: ReactNode;
  confirmPhrase: string | undefined;
  phrase: string;
  onPhraseChange: (phrase: string) => void;
  children: ReactNode;
}

function DialogBody({
  id,
  description,
  confirmPhrase,
  phrase,
  onPhraseChange,
  children,
}: BodyProps) {
  return (
    <div className="nx-dialog__body">
      {description ? (
        <div id={`${id}-description`} className="nx-dialog__description">
          {description}
        </div>
      ) : null}
      {children}
      {confirmPhrase ? (
        <TextField
          label={`Wpisz „${confirmPhrase}”, aby potwierdzić`}
          value={phrase}
          onChange={onPhraseChange}
          autoComplete="off"
          data-autofocus=""
        />
      ) : null}
    </div>
  );
}

interface DialogControl {
  dialog: RefObject<HTMLDialogElement | null>;
  phrase: string;
  setPhrase: (phrase: string) => void;
  blocked: boolean;
  close: () => void;
  handlers: Pick<DialogHTMLAttributes<HTMLDialogElement>, "onCancel" | "onClick" | "onKeyDown">;
}

/** Hook przechowuje stan okna: zamykanie, frazę potwierdzenia oraz obsługę Esc, zasłony i Ctrl+Enter. */
function useDialogControl(props: DialogProps): DialogControl {
  const {
    open,
    onOpenChange,
    variant = "confirm",
    dirty = false,
    confirmPhrase,
    onConfirm,
  } = props;
  const dialog = useDialogElement(open);
  const [phrase, setPhrase] = useState("");
  const blocked =
    confirmPhrase !== undefined && phrase.trim().toLowerCase() !== confirmPhrase.toLowerCase();
  const closableByBackdrop = (variant === "confirm" || variant === "preview") && !dirty;
  const close = () => {
    setPhrase("");
    onOpenChange(false);
  };
  const handlers: DialogControl["handlers"] = {
    onCancel: (event) => {
      event.preventDefault();
      close();
    },
    onClick: (event) => {
      if (closableByBackdrop && event.target === dialog.current) close();
    },
    onKeyDown: (event) => {
      const submit = event.key === "Enter" && (event.ctrlKey || event.metaKey);
      if (variant === "form" && submit && !blocked) void onConfirm?.();
    },
  };
  return { dialog, phrase, setPhrase, blocked, close, handlers };
}

/** Okno dialogowe na natywnym `<dialog>`: zasłona, pułapka fokusu i Esc pochodzą od przeglądarki. */
export function Dialog(props: DialogProps) {
  const { variant = "confirm", title, description, icon, confirmLabel = "Potwierdź" } = props;
  const {
    cancelLabel = "Anuluj",
    onConfirm,
    confirmPhrase,
    footerHint,
    className,
    children,
  } = props;
  const id = useId();
  const control = useDialogControl(props);
  const { phrase, setPhrase, blocked, close } = control;
  return (
    <dialog
      ref={control.dialog}
      className={cx("nx-dialog", className)}
      data-variant={variant}
      data-testid={props["data-testid"]}
      role={variant === "confirm" || variant === "destructive" ? "alertdialog" : undefined}
      aria-labelledby={`${id}-title`}
      aria-describedby={description ? `${id}-description` : undefined}
      {...control.handlers}
    >
      <div className="nx-dialog__panel">
        <DialogHeader id={id} title={title} icon={icon} onClose={close} />
        <DialogBody
          id={id}
          description={description}
          confirmPhrase={confirmPhrase}
          phrase={phrase}
          onPhraseChange={setPhrase}
        >
          {children}
        </DialogBody>
        {onConfirm ? (
          <DialogFooter
            variant={variant}
            confirmLabel={confirmLabel}
            cancelLabel={cancelLabel}
            hint={footerHint}
            blockedReason={blocked ? `Wpisz „${confirmPhrase ?? ""}”, aby odblokować.` : undefined}
            onCancel={close}
            onConfirm={onConfirm}
          />
        ) : null}
      </div>
    </dialog>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
