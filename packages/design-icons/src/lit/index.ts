// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { NxIcon } from "./nx-icon.ts";

export { iconNames, type IconName } from "../names.ts";
export { NxIcon };

declare global {
  interface HTMLElementTagNameMap {
    "nx-icon": NxIcon;
  }
}

if (!customElements.get("nx-icon")) {
  customElements.define("nx-icon", NxIcon);
}
