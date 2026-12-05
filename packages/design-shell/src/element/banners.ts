// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/element/banners.ts
// Responsibility:   Implements banners.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { NxElement } from "@nexus/design-lit";
import {
  bannerPropsFromProblem,
  dismissBanner,
  isBannerDismissed,
  navigate,
  pl,
  SHELL_EVENT,
  type BannerProps,
  type ProblemDetails,
  type ShellContext,
} from "../core/index.ts";
import { define } from "./define.ts";

type Variant = "inline" | "page" | "dialog";

/** Klasa jest wspólną częścią banerów: tytułem, opisem, zużyciem, przyciskiem głównym i zamknięciem. */
abstract class NxBanner extends NxElement {
  static override properties = {
    problem: { attribute: false },
    context: { attribute: false },
    variant: { type: String },
  };

  declare problem: ProblemDetails | null;
  declare context: ShellContext | null;
  declare variant: Variant;
  protected abstract readonly kind: BannerProps["kind"];

  constructor() {
    super();
    this.problem = null;
    this.context = null;
    this.variant = "inline";
  }

  static override projectsContent = false;

  #upgrade(banner: BannerProps): void {
    const detail = {
      problemType: banner.problemType,
      reason: banner.reason,
      service: banner.service,
      url: banner.actionUrl,
    };
    if (this.emit(SHELL_EVENT.premiumUpgrade, detail) && banner.actionUrl !== null) {
      navigate(banner.actionUrl);
    }
  }

  #dismiss(banner: BannerProps): void {
    dismissBanner(banner);
    this.emit(SHELL_EVENT.premiumDismiss, {
      problemType: banner.problemType,
      reason: banner.reason,
      service: banner.service,
    });
    this.requestUpdate();
  }

  override render(): TemplateResult | typeof nothing {
    const banner =
      this.problem === null ? null : bannerPropsFromProblem(this.problem, this.context);
    if (banner?.kind !== this.kind || isBannerDismissed(banner)) return nothing;
    return html`<div
      class="nx-banner"
      role=${this.variant === "inline" ? "status" : nothing}
      data-kind=${banner.kind}
      data-variant=${this.variant}
    >
      <div class="nx-banner__body">
        <p class="nx-banner__title">${banner.title}</p>
        ${banner.detail === null ? nothing : html`<p class="nx-banner__detail">${banner.detail}</p>`}
        ${
          banner.usage === null
            ? nothing
            : html`<nx-progress
                tone="danger"
                .value=${banner.usage.used / banner.usage.limit}
                label=${banner.usage.label}
                value-text=${banner.usage.label}
              ></nx-progress>`
        }
      </div>
      <div class="nx-banner__actions">
        <nx-button
          size="sm"
          variant="primary"
          @click=${() => {
            this.#upgrade(banner);
          }}
          >${banner.actionLabel}</nx-button
        >
        ${
          this.variant === "dialog"
            ? nothing
            : html`<nx-icon-button
                size="sm"
                icon="close"
                label=${pl.banner.dismiss}
                @click=${() => {
                  this.#dismiss(banner);
                }}
              ></nx-icon-button>`
        }
      </div>
    </div>`;
  }
}

/** Baner 402 `premium-required`; tytuł i przycisk wynikają z `reason`. */
export class NxPremiumRequired extends NxBanner {
  protected readonly kind = "premium-required";
}

/** Element jest banerem 429 `plan-limit-exceeded` z paskiem zużycia i propozycją wyższego planu. */
export class NxPlanLimit extends NxBanner {
  protected readonly kind = "plan-limit";
}

define("nx-premium-required", NxPremiumRequired);
define("nx-plan-limit", NxPlanLimit);

declare global {
  interface HTMLElementTagNameMap {
    "nx-premium-required": NxPremiumRequired;
    "nx-plan-limit": NxPlanLimit;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
