// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/core/index.ts
// Responsibility:   Implements index.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export {
  createShellDataSource,
  DEFAULT_CSRF_HEADER,
  DEFAULT_REFRESH_AFTER_MS,
} from "./data-source.ts";
export type {
  LogoutResult,
  SaveResult,
  ShellDataSource,
  ShellDataSourceOptions,
  ShellListener,
} from "./data-source.ts";
export { CACHE_MAX_AGE_MS, DEFAULT_CACHE_KEY, readCache, writeCache, clearCache } from "./cache.ts";
export { parseShellContext } from "./context.ts";
export {
  bannerPropsFromProblem,
  dismissBanner,
  isBannerDismissed,
  isBannerProblem,
  resetDismissedBanners,
  planName,
  problemSlug,
  PROBLEM_EVENT,
  reportProblem,
  type BannerKind,
  type BannerProps,
  type BannerUsage,
} from "./problems.ts";
export {
  AGENT_BAR_POINT,
  activeExtensions,
  isExtensionVisible,
  slotMode,
  type SlotMode,
} from "./visibility.ts";
export {
  buildShellView,
  defaultAppIconUrl,
  searchTarget,
  viewOverrides,
  type ShellView,
  type ViewInputs,
  type ViewOverrides,
  type ViewUser,
} from "./view.ts";
export {
  appIdFromContext,
  INVOKE_EVENT,
  invokeExtension,
  premiumTarget,
  sendFunnelEvent,
  tabSession,
  type ExtensionInvokeDetail,
  type InvokeResult,
} from "./extensions.ts";
export { openResultStream, type ResultSourceFactory, type ResultState } from "./result-stream.ts";
export { getShellSnapshot, publishShell, subscribeShell, type ShellSnapshot } from "./store.ts";
export {
  dispatchShellEvent,
  SHELL_EVENT,
  type AccountAction,
  type ShellEventDetails,
  type ShellEventName,
} from "./events.ts";
export { isSafeAbsoluteUrl, safeNavigationUrl, withQueryParam } from "./urls.ts";
export { format, pl } from "../messages/index.ts";
export type * from "./types.ts";
export {
  focusableIn,
  focusMain,
  isCompactViewport,
  listenDismiss,
  matchesSearchShortcut,
  navigate,
  trapTab,
  watchCompact,
} from "./dom.ts";
export {
  accountEntries,
  unreadLabel,
  type AccountMenuEntry,
  type AccountMenuItem,
} from "./account.ts";

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
