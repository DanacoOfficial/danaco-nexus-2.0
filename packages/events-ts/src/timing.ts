// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/timing.ts
// Responsibility:   Implements timing.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/** Zatrzymanie pętli: uśpienia kończą się natychmiast po `stop()`, a nie po upływie czasu. */
export class Stopper {
  private done = false;
  private resolveStopped: () => void = () => undefined;
  readonly promise = new Promise<void>((resolve) => {
    this.resolveStopped = resolve;
  });

  get stopped(): boolean {
    return this.done;
  }

  stop(): void {
    this.done = true;
    this.resolveStopped();
  }

  /** Czeka podany czas albo do zatrzymania. */
  async sleep(ms: number): Promise<void> {
    let timer: NodeJS.Timeout | undefined;
    await Promise.race([new Promise<void>((resolve) => (timer = setTimeout(resolve, ms))), this.promise]);
    clearTimeout(timer);
  }
}

/** Budzenie pętli z zapamiętaniem powiadomienia wysłanego przed rozpoczęciem czekania. */
export class Wake {
  private set = false;
  private resolveWaiting: (() => void) | undefined;

  notify(): void {
    this.set = true;
    this.resolveWaiting?.();
  }

  /** Czeka na powiadomienie, upływ czasu albo zatrzymanie; zdejmuje sygnał. */
  async wait(timeoutMs: number, stopper: Stopper): Promise<void> {
    if (!this.set && !stopper.stopped) {
      let timer: NodeJS.Timeout | undefined;
      const woken = new Promise<void>((resolve) => {
        this.resolveWaiting = resolve;
        timer = setTimeout(resolve, timeoutMs);
      });
      await Promise.race([woken, stopper.promise]);
      clearTimeout(timer);
      this.resolveWaiting = undefined;
    }
    this.set = false;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
