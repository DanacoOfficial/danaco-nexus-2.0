// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/ui/webui/assistant/assistant_prompt_queue.h
// Responsibility:   Implements assistant_prompt_queue.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — pytanie do asystenta czekające na panel boczny: strona nowej
// karty („Zapytaj Nexus”, ADR-0047) odkłada je dla profilu i otwiera panel, a
// panel odbiera je przy starcie albo po powiadomieniu.

#ifndef NEXUS_BROWSER_UI_WEBUI_ASSISTANT_ASSISTANT_PROMPT_QUEUE_H_
#define NEXUS_BROWSER_UI_WEBUI_ASSISTANT_ASSISTANT_PROMPT_QUEUE_H_

#include <optional>
#include <string>

#include "base/observer_list.h"
#include "base/observer_list_types.h"
#include "base/supports_user_data.h"

class Profile;

namespace nexus {

class AssistantPromptQueue : public base::SupportsUserData::Data {
 public:
  class Observer : public base::CheckedObserver {
   public:
    virtual void OnPromptQueued() = 0;
  };

  // Kolejka profilu; tworzona przy pierwszym użyciu i usuwana razem z profilem.
  static AssistantPromptQueue* GetForProfile(Profile* profile);

  AssistantPromptQueue();
  AssistantPromptQueue(const AssistantPromptQueue&) = delete;
  AssistantPromptQueue& operator=(const AssistantPromptQueue&) = delete;
  ~AssistantPromptQueue() override;

  // Zastępuje pytanie, które nie zostało jeszcze odebrane (liczy się ostatnie
  // polecenie użytkownika).
  void Push(std::string prompt);
  std::optional<std::string> Take();

  void AddObserver(Observer* observer);
  void RemoveObserver(Observer* observer);

 private:
  std::optional<std::string> pending_;
  base::ObserverList<Observer> observers_;
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_UI_WEBUI_ASSISTANT_ASSISTANT_PROMPT_QUEUE_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
