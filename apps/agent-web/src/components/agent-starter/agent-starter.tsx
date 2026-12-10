// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/components/agent-starter/agent-starter.tsx
// Responsibility:   Implements agent-starter.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

import "./agent-starter.css";

/** Stała zawiera przykładowe zadania pokazywane w pustej rozmowie. */
export const STARTER_TASKS: readonly { title: string; text: string }[] = [
  {
    title: "Zbierz informacje",
    text: "Znajdź pięć najnowszych artykułów o cenach energii w Polsce i streść każdy w trzech zdaniach.",
  },
  {
    title: "Przygotuj dokument",
    text: "Przygotuj szablon oferty handlowej dla usług sprzątania biur z cennikiem i warunkami współpracy.",
  },
  {
    title: "Zaplanuj wyjazd",
    text: "Zaplanuj trzydniowy wyjazd do Gdańska dla dwóch osób z noclegiem blisko Starego Miasta.",
  },
];

/** Interfejs opisuje właściwości ekranu startowego pustej rozmowy. */
export interface AgentStarterProps {
  disabled: boolean;
  onPick: (text: string) => void;
}

/** Komponent pokazuje w pustej rozmowie opis możliwości agenta i przykładowe zadania do wysłania jednym kliknięciem. */
export function AgentStarter({ disabled, onPick }: AgentStarterProps) {
  return (
    <div className="agent-starter">
      <h3 className="agent-starter-title">Co agent ma zrobić?</h3>
      <p className="agent-starter-text">
        Opisz zadanie własnymi słowami. Agent rozłoży je na kroki, pokaże użyte narzędzia i przygotuje wynik.
      </p>
      <ul className="agent-starter-list" aria-label="Przykładowe zadania">
        {STARTER_TASKS.map((task) => (
          <li key={task.title}>
            <button type="button" className="agent-starter-task" disabled={disabled} onClick={() => onPick(task.text)}>
              <span className="agent-starter-task-title">{task.title}</span>
              <span className="agent-starter-task-text">{task.text}</span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
