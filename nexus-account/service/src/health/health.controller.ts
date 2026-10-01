import { Controller, Get, HttpCode, Inject, ServiceUnavailableException } from '@nestjs/common';
import { ApiOkResponse, ApiTags } from '@nestjs/swagger';
import type { Redis } from 'ioredis';
import type { Pool } from 'pg';
import { z } from 'zod';
import { PG_POOL } from '../database/database.module.js';
import { REDIS } from '../redis/redis.module.js';

const healthSchema = z.object({ status: z.literal('ok') });

@ApiTags('health')
@Controller('health')
export class HealthController {
  constructor(
    @Inject(PG_POOL) private readonly pool: Pool,
    @Inject(REDIS) private readonly redis: Redis,
  ) {}

  /** Proces żyje (sonda liveness Kubernetes) — bez zależności zewnętrznych, żeby awaria bazy nie restartowała podów. */
  @Get('live')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: healthSchema })
  live(): z.infer<typeof healthSchema> {
    return { status: 'ok' };
  }

  /** Gotowość do ruchu (sonda readiness): baza i Redis odpowiadają. */
  @Get('ready')
  @ApiOkResponse({ standardSchema: healthSchema })
  async ready(): Promise<z.infer<typeof healthSchema>> {
    try {
      await Promise.all([this.pool.query('SELECT 1'), this.redis.ping()]);
    } catch {
      throw new ServiceUnavailableException('Zależności niedostępne');
    }
    return { status: 'ok' };
  }
}
