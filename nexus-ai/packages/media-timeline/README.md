# nexus-ai/packages/media-timeline

## Cel
Pakiet npm `@nexus/media-timeline`: typy dokumentu osi czasu generowane z JSON Schema (`contracts/media-timeline/timeline-1.json`), zapis czasu (`formatTime`, `parseTime`, `ffmpegTime`), rozpoznanie wideo (`isVideo`) i odwzorowanie ujęć montażu na elementy osi czasu (`shotsToTimeline`).

## Kto korzysta
Edytor osi czasu modułu video, moduł audio, agent Nexus (narzędzia `video_*`).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json` | opis pakietu i skrypty (`generate`, `check-generated`, `build`, `test`, `typecheck`) | danaco-official | tak |
| `tsconfig.json`, `tsconfig.build.json` | sprawdzanie typów i budowa do `dist/` | danaco-official | tak |
| `scripts/generate-types.mjs` | generator `src/generated/timeline.ts` ze schematu | danaco-official | tak |
| `src/generated/` | typy wygenerowane (nie edytować ręcznie) | `pnpm generate` | tak |
| `src/` | kod i testy pakietu | danaco-official | tak |
| `vitest.config.ts` | zakres testów vitest w pakiecie (`src/**/*.test.ts`) | danaco-official | tak |
| `dist/` | wynik budowy, poza gitem | `pnpm build` | nie |

## Sprzątanie
`dist/` usuwa się poleceniem rm; resztą zarządza git.
