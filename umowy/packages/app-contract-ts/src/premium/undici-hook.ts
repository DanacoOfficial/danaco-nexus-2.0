import type { Dispatcher } from "undici";
import type { EgressGuard } from "./guard.js";

export interface UndiciGlobals {
  getGlobalDispatcher(): Dispatcher;
  setGlobalDispatcher(dispatcher: Dispatcher): void;
}

let restore: (() => void) | undefined;

export function installUndiciGuard(guard: EgressGuard, undici: UndiciGlobals): void {
  uninstallUndiciGuard();
  const original = undici.getGlobalDispatcher();
  const interceptor: Dispatcher.DispatcherComposeInterceptor = (dispatch) => (options, handler) => {
    guard.check(`${options.origin}${options.path}`);
    return dispatch(options, handler);
  };
  undici.setGlobalDispatcher(original.compose(interceptor));
  restore = () => undici.setGlobalDispatcher(original);
}

export function uninstallUndiciGuard(): void {
  restore?.();
  restore = undefined;
}
