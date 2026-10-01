import type { INestApplication } from '@nestjs/common';
import { DocumentBuilder, SwaggerModule, type OpenAPIObject } from '@nestjs/swagger';
import { z } from 'zod';

/**
 * Dokument OpenAPI 3.1 z kodu. Schematy zod są konwertowane do JSON Schema draft 2020-12 —
 * dialekt OpenAPI 3.1 (wbudowany konwerter @nestjs/swagger celuje w 3.0).
 */
export function buildOpenApiDocument(app: INestApplication): OpenAPIObject {
  const config = new DocumentBuilder()
    .setOpenAPIVersion('3.1.0')
    .setTitle('Nexus Assistant API')
    .setDescription(
      'Asystent AI: rozmowy ze streamingiem SSE, dostawcy modeli, klucze użytkownika, limity, dokumenty.',
    )
    .setVersion('1.0.0')
    .addBearerAuth({ type: 'http', scheme: 'bearer', bearerFormat: 'JWT' }, 'bearer')
    .build();
  return SwaggerModule.createDocument(app, config, {
    operationIdFactory: (controller, method) =>
      `${controller.replace(/Controller$/, '')}_${method}`,
    standardSchemaConverter: (schema, { schemaType }) => {
      const converted = z.toJSONSchema(schema as z.ZodType, {
        target: 'draft-2020-12',
        io: schemaType,
        unrepresentable: 'any',
      }) as Record<string, unknown>;
      // $schema (dialekt) wynika z wersji dokumentu OpenAPI; $defs trafiają do components.schemas.
      const { $defs, ...rest } = converted;
      delete rest.$schema;
      return { schema: rest, components: ($defs ?? {}) as Record<string, unknown> };
    },
  });
}
