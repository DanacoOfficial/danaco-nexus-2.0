export const STUDIO_API_PREFIX = "/api/studio/v1";

/** Ścieżka trasy API modułu studio; `path` zaczyna się od ukośnika. */
export function studioApiPath(path: string): string {
  if (!path.startsWith("/")) {
    throw new Error(`Ścieżka trasy musi zaczynać się od ukośnika: ${path}`);
  }
  return `${STUDIO_API_PREFIX}${path}`;
}
