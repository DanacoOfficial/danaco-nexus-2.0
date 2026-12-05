// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/kbd.tsx
// Responsibility:   Implements kbd.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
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

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
