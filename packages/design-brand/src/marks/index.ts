import { agent } from "./agent.js";
import { agents } from "./agents.js";
import { ai } from "./ai.js";
import { audio } from "./audio.js";
import { builder } from "./builder.js";
import { calendar } from "./calendar.js";
import { chat } from "./chat.js";
import { cloud } from "./cloud.js";
import { contacts } from "./contacts.js";
import { home } from "./home.js";
import { mail } from "./mail.js";
import { memory } from "./memory.js";
import { nexus } from "./nexus.js";
import { one } from "./one.js";
import { password } from "./password.js";
import { photos } from "./photos.js";
import { premium } from "./premium.js";
import { search } from "./search.js";
import { studio } from "./studio.js";
import { video } from "./video.js";
import { wallet } from "./wallet.js";
import { workspace } from "./workspace.js";
import { MARK_IDS } from "./types.js";
import type { Mark, MarkId } from "./types.js";

const BY_ID: Record<MarkId, Mark> = {
  nexus,
  home,
  mail,
  one,
  cloud,
  photos,
  calendar,
  contacts,
  password,
  wallet,
  chat,
  search,
  premium,
  agent,
  ai,
  memory,
  workspace,
  builder,
  studio,
  video,
  audio,
  agents,
};

export const MARKS: readonly Mark[] = MARK_IDS.map((id) => BY_ID[id]);

export function markById(id: MarkId): Mark {
  return BY_ID[id];
}

export { MARK_IDS };
export type { Mark, MarkId };
