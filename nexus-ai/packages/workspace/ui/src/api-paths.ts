export const WORKSPACE_API_PREFIX = "/api/workspace/v1";

export function workspaceApiPath(path: string): string {
  if (!path.startsWith("/")) {
    throw new Error(`Ścieżka API musi zaczynać się od ukośnika: ${path}`);
  }
  return `${WORKSPACE_API_PREFIX}${path}`;
}
