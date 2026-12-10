// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/request-banner/request-banner.tsx
// Responsibility:   Implements request-banner.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Button } from "@nexus/design-react";
import "./request-banner.css";

/** Interfejs opisuje właściwości paska prośby o rozmowę. */
export interface RequestBannerProps {
  sender: string;
  busy: boolean;
  onAccept: () => void;
  onDecline: () => void;
  onBlock: () => void;
}

/** Komponent pyta adresata prośby, czy przyjmuje rozmowę od nowej osoby. */
export function RequestBanner({ sender, busy, onAccept, onDecline, onBlock }: RequestBannerProps) {
  return (
    <section className="request-banner" aria-labelledby="request-banner-title">
      <h2 id="request-banner-title" className="request-banner-title">
        {sender} chce z Tobą rozmawiać
      </h2>
      <p className="request-banner-text">
        Możesz przeczytać wiadomości. Odpowiesz po przyjęciu prośby; nadawca nie wie, czy je przeczytano.
      </p>
      <div className="request-banner-actions">
        <Button variant="primary" onClick={onAccept} loading={busy}>
          Przyjmij
        </Button>
        <Button variant="secondary" onClick={onDecline} disabled={busy}>
          Odrzuć
        </Button>
        <Button variant="ghost" onClick={onBlock} disabled={busy}>
          Zablokuj
        </Button>
      </div>
    </section>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
