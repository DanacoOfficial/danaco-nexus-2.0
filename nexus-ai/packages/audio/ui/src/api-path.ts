export const AUDIO_API_PREFIX = "/api/audio/v1";

/** Ścieżka trasy API modułu audio; `path` zaczyna się od ukośnika. */
export function audioApiPath(path: string): string {
  if (!path.startsWith("/")) {
    throw new Error(`Ścieżka trasy musi zaczynać się od ukośnika: ${path}`);
  }
  return `${AUDIO_API_PREFIX}${path}`;
}
