// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/settings-view/settings-view.tsx
// Responsibility:   Implements settings-view.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useState } from "react";
import { Button, Skeleton, Switch } from "@nexus/design-react";
import { IconArrowLeft } from "@nexus/design-icons/react";
import type { ChatApi } from "../../api/client.ts";
import { messageOf } from "../../api/problem.ts";
import type { BlockItem, ChatSettings } from "../../api/types.ts";
import { personLabel, shortTime } from "../../format.ts";
import { routeHash } from "../../route.ts";
import "./settings-view.css";

/** Interfejs opisuje właściwości widoku ustawień czatu. */
export interface SettingsViewProps {
  api: ChatApi;
  me: string | undefined;
  names: ReadonlyMap<string, string>;
}

type Flag = "read_receipts" | "presence_visible" | "last_seen_visible";

const FLAGS: readonly { key: Flag; label: string; description: string }[] = [
  { key: "read_receipts", label: "Potwierdzenia odczytu", description: "Inni widzą, że przeczytano ich wiadomość." },
  { key: "presence_visible", label: "Status obecności", description: "Inni widzą, że korzystasz teraz z czatu." },
  { key: "last_seen_visible", label: "Ostatnia aktywność", description: "Inni widzą czas ostatniej aktywności." },
];

function usePrivacy(api: ChatApi) {
  const [settings, setSettings] = useState<ChatSettings | undefined>(undefined);
  const [blocks, setBlocks] = useState<BlockItem[]>([]);
  const [error, setError] = useState<string | undefined>(undefined);
  useEffect(() => {
    Promise.all([api.settings(), api.blocks()]).then(
      ([loaded, blocked]) => {
        setSettings(loaded);
        setBlocks(blocked);
      },
      (failure: unknown) => setError(messageOf(failure)),
    );
  }, [api]);
  const save = async (next: ChatSettings) => {
    try {
      setSettings(await api.saveSettings(next));
      setError(undefined);
    } catch (failure) {
      setError(messageOf(failure));
    }
  };
  const unblock = async (userId: string) => {
    try {
      await api.unblock(userId);
      setBlocks((current) => current.filter((item) => item.user_id !== userId));
    } catch (failure) {
      setError(messageOf(failure));
    }
  };
  return { settings, blocks, error, save, unblock };
}

/** Komponent pokazuje ustawienia prywatności czatu i listę zablokowanych osób. */
export function SettingsView({ api, me, names }: SettingsViewProps) {
  const { settings, blocks, error, save, unblock } = usePrivacy(api);
  return (
    <section className="settings-view" aria-labelledby="settings-view-title">
      <a className="settings-view-back" href={routeHash({ view: "inbox" })}>
        <IconArrowLeft size={20} />
        Rozmowy
      </a>
      <h1 id="settings-view-title" className="settings-view-title">
        Ustawienia czatu
      </h1>
      {error !== undefined && (
        <p className="settings-view-error" role="alert">
          {error}
        </p>
      )}
      <h2 className="settings-view-heading">Prywatność</h2>
      {settings === undefined ? (
        <Skeleton shape="text" lines={4} />
      ) : (
        <div className="settings-view-group">
          {FLAGS.map((flag) => (
            <Switch
              key={flag.key}
              label={flag.label}
              description={flag.description}
              checked={settings[flag.key]}
              onChange={(checked) => save({ ...settings, [flag.key]: checked })}
            />
          ))}
          <Switch
            label="Wiadomości tylko od kontaktów"
            description="Osoby spoza kontaktów nie mogą rozpocząć z Tobą rozmowy."
            checked={settings.who_can_message === "contacts_only"}
            onChange={(checked) => save({ ...settings, who_can_message: checked ? "contacts_only" : "contacts_and_requests" })}
          />
        </div>
      )}
      <h2 className="settings-view-heading">Zablokowane osoby</h2>
      {blocks.length === 0 ? (
        <p className="settings-view-empty">Nie zablokowano nikogo.</p>
      ) : (
        <ul className="settings-view-blocks">
          {blocks.map((item) => (
            <li key={item.user_id} className="settings-view-block">
              <span className="settings-view-person">{personLabel(item.user_id, me, names)}</span>
              <span className="settings-view-since">od {shortTime(item.created_at)}</span>
              <Button variant="secondary" size="sm" onClick={() => void unblock(item.user_id)}>
                Odblokuj
              </Button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
