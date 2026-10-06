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
