import { isSafeAbsoluteUrl, isSameOriginPath, type UrlPolicy } from "./urls.ts";
import type { ShellApp, ShellContext, ShellExtension } from "./types.ts";

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isApp(value: unknown, policy: UrlPolicy): value is ShellApp {
  if (!isRecord(value)) return false;
  return (
    typeof value["id"] === "string" &&
    typeof value["product_name"] === "string" &&
    typeof value["icon"] === "string" &&
    isSafeAbsoluteUrl(value["url"], policy)
  );
}

function isExtension(value: unknown): value is ShellExtension {
  if (!isRecord(value)) return false;
  const action = value["action"];
  return (
    typeof value["id"] === "string" &&
    typeof value["point"] === "string" &&
    typeof value["service"] === "string" &&
    typeof value["label"] === "string" &&
    isRecord(action) &&
    typeof action["method"] === "string" &&
    typeof action["path"] === "string"
  );
}

/**
 * Przyjmuje odpowiedź BFF jako `ShellContext` albo zwraca `null`. Wpisy rejestru z adresem
 * innym niż `https:` są pomijane pojedynczo, bo jeden zły wpis nie może wyłączyć całego paska.
 */
export function parseShellContext(value: unknown, policy: UrlPolicy = {}): ShellContext | null {
  if (!isRecord(value) || value["context_version"] !== 1) return null;
  const user = value["user"];
  const links = value["links"];
  if (!isRecord(user) || !isRecord(links) || !isRecord(value["preferences"])) return null;
  if (!Array.isArray(value["apps"]) || !Array.isArray(value["services"])) return null;
  if (typeof user["name"] !== "string" || typeof user["initials"] !== "string") return null;
  if (typeof links["home"] !== "string" || !isSameOriginPath(links["logout"])) return null;
  const apps = value["apps"].filter((app): app is ShellApp => isApp(app, policy));
  const extensions = Array.isArray(value["extensions"])
    ? value["extensions"].filter(isExtension)
    : [];
  return { ...(value as unknown as ShellContext), apps, extensions };
}
