export type Distribution = "npm" | "release";

export interface Asset {
  /** Ścieżka względem katalogu wyjściowego, z ukośnikami. */
  readonly path: string;
  readonly content: Buffer | string;
  /** `npm` — wchodzi do paczki; `release` — tylko do katalogu wersji rejestru (rastry). */
  readonly distribution: Distribution;
}

export const vector = (path: string, content: string): Asset => ({
  path,
  content,
  distribution: "npm",
});

export const release = (path: string, content: Buffer | string): Asset => ({
  path,
  content,
  distribution: "release",
});
