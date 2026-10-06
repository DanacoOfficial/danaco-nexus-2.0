export const BUILDER_API_PREFIX = "/api/builder/v1";

/** Adres trasy API modułu; ścieżka musi zaczynać się od `/` i nie może wychodzić poza prefiks. */
export function builderApiUrl(path: string): string {
  if (!path.startsWith("/") || path.startsWith("//")) {
    throw new Error(`Ścieżka API musi zaczynać się od pojedynczego znaku /: ${path}`);
  }
  if (path.split("/").includes("..")) {
    throw new Error(`Ścieżka API nie może zawierać segmentu "..": ${path}`);
  }
  return `${BUILDER_API_PREFIX}${path}`;
}
