// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/index.ts
// Responsibility:   Implements index.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export {
  cx,
  type BaseProps,
  type ControlSize,
  type IconSlot,
  type Shortcut,
  type Tone,
} from "./types.ts";

export { useReducedMotion } from "./hooks/use-reduced-motion.ts";
export { useReveal, type RevealOptions, type RevealResult } from "./hooks/use-reveal.ts";

export {
  Button,
  IconButton,
  type ButtonProps,
  type ButtonVariant,
  type IconButtonProps,
} from "./components/button.tsx";
export { Kbd, type KbdProps } from "./components/kbd.tsx";

export { Field, describedBy, type FieldProps } from "./components/field.tsx";
export {
  OneTimeCodeField,
  PasswordField,
  TextField,
  type OneTimeCodeFieldProps,
  type PasswordFieldProps,
  type TextFieldProps,
} from "./components/text-field.tsx";
export { Textarea, type TextareaProps } from "./components/textarea.tsx";
export { Select, type SelectOption, type SelectProps } from "./components/select.tsx";
export { Checkbox, type CheckboxProps } from "./components/checkbox.tsx";
export { Switch, type SwitchProps } from "./components/switch.tsx";

export { Dialog, type DialogProps, type DialogVariant } from "./components/dialog.tsx";
export { Sheet, type SheetProps, type SheetSide } from "./components/sheet.tsx";
export { Menu, type MenuEntry, type MenuItemData, type MenuProps } from "./components/menu.tsx";
export { Tooltip, type TooltipProps } from "./components/tooltip.tsx";
export {
  CommandPalette,
  useCommandPaletteShortcut,
  type CommandGroup,
  type CommandItem,
  type CommandMode,
  type CommandPaletteProps,
  type CommandRunOptions,
} from "./components/command-palette.tsx";

export { Card, type CardProps } from "./components/card.tsx";
export { Badge, Tag, type BadgeProps, type TagProps } from "./components/badge.tsx";
export { Avatar, initialsOf, type AvatarProps } from "./components/avatar.tsx";
export { Table, type TableColumn, type TableProps, type TableSort } from "./components/table.tsx";
export { Tabs, type TabItem, type TabsProps } from "./components/tabs.tsx";
export {
  Progress,
  ProgressRing,
  Spinner,
  type ProgressProps,
  type ProgressRingProps,
  type SpinnerProps,
} from "./components/progress.tsx";
export { Skeleton, type SkeletonProps } from "./components/skeleton.tsx";
export {
  EmptyState,
  type EmptyStateAction,
  type EmptyStateProps,
  type EmptyStateVariant,
} from "./components/empty-state.tsx";
export { ErrorBoundary, type ErrorBoundaryProps } from "./components/error-boundary.tsx";
export {
  ToastProvider,
  ToastRegion,
  useToast,
  type ToastApi,
  type ToastData,
  type ToastOptions,
  type ToastProviderProps,
  type ToastRegionProps,
  type ToastVariant,
} from "./components/toast.tsx";
export { Announcer, announce } from "./components/announcer.tsx";

export { SidePanel, type SidePanelProps } from "./components/side-panel.tsx";
export { Cluster, Stack, type ClusterProps, type StackProps } from "./components/stack.tsx";
export { PageTransition, type PageTransitionProps } from "./components/page-transition.tsx";
export { Stagger, staggerDelay, type StaggerProps } from "./components/stagger.tsx";

export {
  AgentStatus,
  formatClock,
  type AgentRun,
  type AgentStatusProps,
  type AgentStepData,
  type AgentStepState,
} from "./components/agent-status.tsx";
export {
  BeforeAfterCompare,
  type BeforeAfterCompareProps,
} from "./components/before-after-compare.tsx";

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
