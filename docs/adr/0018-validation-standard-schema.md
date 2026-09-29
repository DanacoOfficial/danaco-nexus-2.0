# ADR-0018: Walidacja i kontrakt OpenAPI 3.1 przez Standard Schema (zod 4) wbudowany w NestJS 12

- Status: przyjęta
- Data: 2026-09-29

## Kontekst

ADR-0006 zakładał `nestjs-zod`. Na 29.09.2026 `nestjs-zod` 5.5 deklaruje zgodność z `@nestjs/common` `^10 || ^11`,
a usługi używają NestJS 12. NestJS 12 ma natywną obsługę Standard Schema: `StandardSchemaValidationPipe`
i opcję `schema` w dekoratorach parametrów (`@Body({ schema })`), a `@nestjs/swagger` 12 czyta te schematy
(`standardSchema` w `@ApiResponse`, opcja `standardSchemaConverter` dokumentu).

| Kryterium | Standard Schema (NestJS 12) | nestjs-zod | class-validator |
|---|---|---|---|
| Zgodność z NestJS 12 | natywna | brak (peer ^11) | tak |
| Jeden schemat: walidacja + typ + OpenAPI | tak | tak | nie (DTO + dekoratory) |
| OpenAPI 3.1 (JSON Schema 2020-12) | tak — własny konwerter `z.toJSONSchema(..., { target: 'draft-2020-12' })` | 3.0 | 3.0 |

## Wynik decyzji

Walidacja: globalny `StandardSchemaValidationPipe`; schematy zod 4 przy parametrach. Kontrakt: `buildOpenApiDocument`
z `setOpenAPIVersion('3.1.0')` i konwerterem draft 2020-12. `@nestjs/swagger` zapisuje `const` jako równoważne
`enum: [wartość]` — poprawne w OpenAPI 3.1.
