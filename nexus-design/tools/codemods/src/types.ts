/** Wynik przekształcenia jednego pliku. */
export interface TransformResult {
  readonly output: string;
  /** Liczba zamienionych wystąpień. */
  readonly changes: number;
  /** Miejsca, których przekształcenie nie obejmuje i które wymagają ręcznej zmiany. */
  readonly warnings: readonly string[];
}

export interface TransformContext {
  /** Zmienia także deklaracje starych zmiennych, nie tylko odwołania `var(--…)`. */
  readonly declarations: boolean;
  /** Rozszerzenie przekształcanego pliku z kropką, małymi literami, np. `.css`. */
  readonly extension: string;
}

export type Transform = (source: string, context: TransformContext) => TransformResult;

export function unchanged(source: string, warnings: readonly string[] = []): TransformResult {
  return { output: source, changes: 0, warnings };
}
