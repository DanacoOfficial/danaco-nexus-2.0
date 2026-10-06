export const VIDEO_API_PREFIX = "/api/video/v1";

/** Ścieżka trasy API modułu video; `path` zaczyna się od ukośnika. */
export function videoApiPath(path: string): string {
  if (!path.startsWith("/")) {
    throw new Error(`Ścieżka trasy musi zaczynać się od ukośnika: ${path}`);
  }
  return `${VIDEO_API_PREFIX}${path}`;
}
