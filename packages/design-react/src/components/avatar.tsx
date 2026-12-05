// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/avatar.tsx
// Responsibility:   Implements avatar.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { initialsOf } from "@nexus/design-styles";
import { cx, type BaseProps } from "../types.ts";

export interface AvatarProps extends BaseProps {
  /** Imię i nazwisko albo nazwa; z niej powstają inicjały i tekst alternatywny. */
  name: string;
  /** Adres obrazu; bez niego pokazywane są inicjały. */
  src?: string | null;
  size?: "sm" | "md" | "lg";
}

export { initialsOf };

export function Avatar({ name, src, size = "md", className, ...rest }: AvatarProps) {
  return (
    <span className={cx("nx-avatar", className)} data-size={size} {...rest}>
      {src ? (
        <img className="nx-avatar__image" src={src} alt={name} />
      ) : (
        <span role="img" aria-label={name}>
          {initialsOf(name)}
        </span>
      )}
    </span>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
