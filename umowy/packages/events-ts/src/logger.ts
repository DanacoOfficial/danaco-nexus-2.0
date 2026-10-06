/** Dziennik biblioteki: komunikaty bez treści danych, wyłącznie klasy błędów i identyfikatory. */
export interface Logger {
  warn(message: string): void;
  error(message: string): void;
}

export const defaultLogger: Logger = {
  warn: (message) => console.warn(`nexus-events: ${message}`),
  error: (message) => console.error(`nexus-events: ${message}`),
};

export function errorLabel(error: unknown): string {
  return error instanceof Error ? error.constructor.name : typeof error;
}
