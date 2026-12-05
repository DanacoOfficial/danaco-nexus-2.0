// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/src/auth-gallery.tsx
// Responsibility:   Implements auth-gallery.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import { AUTH_STATES, type AuthState } from "./auth-states.tsx";
import "./auth-gallery.css";

const EVENT_LABELS: Readonly<Record<string, string>> = {
  "passkey-success": "logowanie kluczem dostępu zakończone",
  "passkey-cancelled": "logowanie kluczem dostępu anulowane",
  "passkey-failed": "logowanie kluczem dostępu nie powiodło się",
};

function StatePage({ state }: { state: AuthState }) {
  const [event, setEvent] = useState("");
  return (
    <main className="auth-gallery">
      <p>
        <a className="auth-gallery__link" href="auth.html">
          Wszystkie stany
        </a>
      </p>
      <h1 className="auth-gallery__title">{state.title}</h1>
      {state.render(setEvent)}
      <p role="status" className="auth-gallery__event" data-event={event || undefined}>
        {event ? `Zdarzenie: ${EVENT_LABELS[event] ?? event}` : ""}
      </p>
    </main>
  );
}

function Index() {
  return (
    <main className="auth-gallery">
      <h1 className="auth-gallery__title">Ekrany logowania i weryfikacji dwuetapowej</h1>
      <ul className="auth-gallery__list">
        {AUTH_STATES.map((state) => (
          <li key={state.id}>
            <a href={`auth.html?stan=${state.id}`}>{state.title}</a>
          </li>
        ))}
      </ul>
    </main>
  );
}

const root = document.querySelector("#root");
const requested = new URLSearchParams(location.search).get("stan");
const state = AUTH_STATES.find((candidate) => candidate.id === requested);
if (state?.withoutWebAuthn) Reflect.deleteProperty(window, "PublicKeyCredential");
if (root) {
  createRoot(root).render(
    <StrictMode>{state ? <StatePage state={state} /> : <Index />}</StrictMode>,
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
