// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/react/banners.tsx
// Responsibility:   Implements banners.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Button, IconButton, Progress } from "@nexus/design-react";
import { IconClose } from "@nexus/design-icons/react";
import {
  bannerPropsFromProblem,
  dismissBanner,
  isBannerDismissed,
  pl,
  type BannerProps,
  type ProblemDetails,
  type ShellContext,
} from "../core/index.ts";
import { useState } from "react";

export type BannerVariant = "inline" | "page" | "dialog";

export interface BannerComponentProps {
  problem: ProblemDetails;
  context?: ShellContext | null;
  variant?: BannerVariant;
  onUpgrade?: (props: BannerProps) => void;
  onDismiss?: (props: BannerProps) => void;
}

interface BannerViewProps {
  banner: BannerProps;
  variant: BannerVariant;
  onUpgrade: ((props: BannerProps) => void) | undefined;
  onDismiss: ((props: BannerProps) => void) | undefined;
}

function BannerView({ banner, variant, onUpgrade, onDismiss }: BannerViewProps) {
  const [hidden, setHidden] = useState(() => isBannerDismissed(banner));
  if (hidden) return null;
  return (
    <div
      className="nx-banner"
      role={variant === "inline" ? "status" : undefined}
      data-kind={banner.kind}
      data-variant={variant}
    >
      <div className="nx-banner__body">
        <p className="nx-banner__title">{banner.title}</p>
        {banner.detail === null ? null : <p className="nx-banner__detail">{banner.detail}</p>}
        {banner.usage === null ? null : (
          <Progress
            value={banner.usage.used / banner.usage.limit}
            label={banner.usage.label}
            valueText={banner.usage.label}
            tone="danger"
          />
        )}
      </div>
      <div className="nx-banner__actions">
        <Button
          size="sm"
          variant="primary"
          onClick={() => {
            onUpgrade?.(banner);
          }}
        >
          {banner.actionLabel}
        </Button>
        {variant === "dialog" ? null : (
          <IconButton
            size="sm"
            icon={<IconClose size={18} />}
            label={pl.banner.dismiss}
            onClick={() => {
              dismissBanner(banner);
              setHidden(true);
              onDismiss?.(banner);
            }}
          />
        )}
      </div>
    </div>
  );
}

function BannerComponent({ kind, ...props }: BannerComponentProps & { kind: BannerProps["kind"] }) {
  const banner = bannerPropsFromProblem(props.problem, props.context ?? null);
  if (banner?.kind !== kind) return null;
  return (
    <BannerView
      banner={banner}
      variant={props.variant ?? "inline"}
      onUpgrade={props.onUpgrade}
      onDismiss={props.onDismiss}
    />
  );
}

/** Baner 402 `premium-required`; tytuł i przycisk wynikają z `reason` (tabela „Teksty banera według `reason`” architektury design). */
export function PremiumRequiredBanner(props: BannerComponentProps) {
  return <BannerComponent kind="premium-required" {...props} />;
}

/** Komponent renderuje baner 429 `plan-limit-exceeded` z paskiem zużycia i propozycją wyższego planu. */
export function PlanLimitBanner(props: BannerComponentProps) {
  return <BannerComponent kind="plan-limit" {...props} />;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
