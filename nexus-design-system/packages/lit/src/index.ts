import { NxButton } from './button.ts';
import { NxCard } from './card.ts';
import { NxDialog } from './dialog.ts';
import { NxAvatar, NxBadge, NxEmptyState, NxProgress, NxSpinner } from './feedback.ts';
import { NxMenu, NxMenuItem } from './menu.ts';
import { NxSidePanel } from './side-panel.ts';
import { NxTabs } from './tabs.ts';
import { NxTextField } from './text-field.ts';
import { NxToastRegion } from './toast.ts';
import { NxCheckbox, NxSwitch } from './toggles.ts';

export {
  NxAvatar,
  NxBadge,
  NxButton,
  NxCard,
  NxCheckbox,
  NxDialog,
  NxEmptyState,
  NxMenu,
  NxMenuItem,
  NxProgress,
  NxSidePanel,
  NxSpinner,
  NxSwitch,
  NxTabs,
  NxTextField,
  NxToastRegion,
};
export type { ButtonSize, ButtonVariant } from './button.ts';
export type { BadgeTone } from './feedback.ts';
export type { TabDefinition } from './tabs.ts';
export type { ToastMessage, ToastTone } from './toast.ts';

export const elementDefinitions = {
  'nx-avatar': NxAvatar,
  'nx-badge': NxBadge,
  'nx-button': NxButton,
  'nx-card': NxCard,
  'nx-checkbox': NxCheckbox,
  'nx-dialog': NxDialog,
  'nx-empty-state': NxEmptyState,
  'nx-menu': NxMenu,
  'nx-menu-item': NxMenuItem,
  'nx-progress': NxProgress,
  'nx-side-panel': NxSidePanel,
  'nx-spinner': NxSpinner,
  'nx-switch': NxSwitch,
  'nx-tabs': NxTabs,
  'nx-text-field': NxTextField,
  'nx-toast-region': NxToastRegion,
} as const;

/** Rejestruje wszystkie elementy; wywołanie wielokrotne jest bezpieczne (np. kilka stron WebUI w jednym procesie). */
export function defineNexusElements(registry: CustomElementRegistry = customElements): void {
  for (const [name, element] of Object.entries(elementDefinitions)) {
    if (registry.get(name) === undefined) registry.define(name, element);
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'nx-avatar': NxAvatar;
    'nx-badge': NxBadge;
    'nx-button': NxButton;
    'nx-card': NxCard;
    'nx-checkbox': NxCheckbox;
    'nx-dialog': NxDialog;
    'nx-empty-state': NxEmptyState;
    'nx-menu': NxMenu;
    'nx-menu-item': NxMenuItem;
    'nx-progress': NxProgress;
    'nx-side-panel': NxSidePanel;
    'nx-spinner': NxSpinner;
    'nx-switch': NxSwitch;
    'nx-tabs': NxTabs;
    'nx-text-field': NxTextField;
    'nx-toast-region': NxToastRegion;
  }
}
