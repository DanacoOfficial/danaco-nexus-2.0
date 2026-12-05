// Nexus One — pytanie do asystenta czekające na panel boczny (ADR-0047).

#include "nexus/browser/ui/webui/assistant/assistant_prompt_queue.h"

#include <memory>
#include <utility>

#include "chrome/browser/profiles/profile.h"

namespace nexus {

namespace {

const char kUserDataKey[] = "nexus_assistant_prompt_queue";

}  // namespace

// static
AssistantPromptQueue* AssistantPromptQueue::GetForProfile(Profile* profile) {
  auto* queue =
      static_cast<AssistantPromptQueue*>(profile->GetUserData(kUserDataKey));
  if (!queue) {
    auto created = std::make_unique<AssistantPromptQueue>();
    queue = created.get();
    profile->SetUserData(kUserDataKey, std::move(created));
  }
  return queue;
}

AssistantPromptQueue::AssistantPromptQueue() = default;
AssistantPromptQueue::~AssistantPromptQueue() = default;

void AssistantPromptQueue::Push(std::string prompt) {
  pending_ = std::move(prompt);
  for (Observer& observer : observers_) {
    observer.OnPromptQueued();
  }
}

std::optional<std::string> AssistantPromptQueue::Take() {
  return std::exchange(pending_, std::nullopt);
}

void AssistantPromptQueue::AddObserver(Observer* observer) {
  observers_.AddObserver(observer);
}

void AssistantPromptQueue::RemoveObserver(Observer* observer) {
  observers_.RemoveObserver(observer);
}

}  // namespace nexus
