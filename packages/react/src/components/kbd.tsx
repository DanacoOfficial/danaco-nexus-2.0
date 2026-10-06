import { cx, shortcutLabel, type BaseProps, type Shortcut } from "../types.ts";

export interface KbdProps extends BaseProps {
  keys: Shortcut;
  variant?: "default" | "inverse" | "on-accent";
}

export function Kbd({ keys, variant = "default", className, ...rest }: KbdProps) {
  return (
    <span className={cx("nx-kbd", className)} data-variant={variant} {...rest}>
      {keys.map((key) => (
        <kbd key={key} className="nx-kbd__key">
          {shortcutLabel(key)}
        </kbd>
      ))}
    </span>
  );
}
