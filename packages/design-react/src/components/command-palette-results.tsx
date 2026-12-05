// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/command-palette-results.tsx
// Responsibility:   Implements command-palette-results.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Badge } from "./badge.tsx";
import type { CommandGroup, CommandItem } from "./command-palette-types.ts";
import { Kbd } from "./kbd.tsx";

const GROUP_LABEL: Record<CommandGroup, string> = {
  files: "Pliki",
  conversations: "Rozmowy",
  projects: "Projekty",
  commands: "Polecenia",
  tools: "Narzędzia",
};

export function groupItems(items: readonly CommandItem[]): [CommandGroup, CommandItem[]][] {
  const groups = new Map<CommandGroup, CommandItem[]>();
  for (const item of items) groups.set(item.group, [...(groups.get(item.group) ?? []), item]);
  return [...groups.entries()];
}

interface ResultsProps {
  id: string;
  groups: readonly [CommandGroup, readonly CommandItem[]][];
  flat: readonly CommandItem[];
  active: number;
  onActive: (index: number) => void;
  onRun: (item: CommandItem, sideBySide: boolean) => void;
}

export function Results({ id, groups, flat, active, onActive, onRun }: ResultsProps) {
  return (
    <>
      {groups.map(([group, list]) => (
        <li key={group} role="none">
          <p className="nx-command-palette__group-label">{GROUP_LABEL[group]}</p>
          <ul role="group" aria-label={GROUP_LABEL[group]} className="nx-command-palette__group">
            {list.map((item) => {
              const index = flat.indexOf(item);
              return (
                <li
                  key={item.id}
                  id={`${id}-${item.id}`}
                  role="option"
                  className="nx-command-palette__option"
                  aria-selected={index === active}
                  onMouseEnter={() => {
                    onActive(index);
                  }}
                  onClick={(event) => {
                    onRun(item, event.ctrlKey || event.metaKey);
                  }}
                >
                  {item.icon ? (
                    <span className="nx-command-palette__option-icon">{item.icon}</span>
                  ) : null}
                  <span className="nx-command-palette__option-label">
                    {item.label}
                    {item.description ? (
                      <span className="nx-command-palette__option-description">
                        {" "}
                        · {item.description}
                      </span>
                    ) : null}
                  </span>
                  {item.semanticMatch ? <Badge tone="ai">trafienie po znaczeniu</Badge> : null}
                  {item.meta ? (
                    <span className="nx-command-palette__option-meta">{item.meta}</span>
                  ) : null}
                  {item.shortcut ? <Kbd keys={item.shortcut} /> : null}
                </li>
              );
            })}
          </ul>
        </li>
      ))}
    </>
  );
}

export function Footer({ sideBySide }: { sideBySide: boolean }) {
  return (
    <div className="nx-command-palette__footer">
      <span className="nx-command-palette__hint">
        <Kbd keys={["↑", "↓"]} /> wybór
      </span>
      <span className="nx-command-palette__hint">
        <Kbd keys={["⏎"]} /> otwórz
      </span>
      {sideBySide ? (
        <span className="nx-command-palette__hint">
          <Kbd keys={["Shift", "⏎"]} /> otwórz obok
        </span>
      ) : null}
      <span className="nx-command-palette__hint">
        <Kbd keys={["Ctrl", "⏎"]} /> zapytaj asystenta
      </span>
      <span className="nx-command-palette__hint">
        <Kbd keys={["Tab"]} /> tryb
      </span>
      <span className="nx-command-palette__hint" data-end="">
        <Kbd keys={["Esc"]} /> zamknij
      </span>
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
