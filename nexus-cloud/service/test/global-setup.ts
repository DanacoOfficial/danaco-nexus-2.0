import { PostgreSqlContainer, type StartedPostgreSqlContainer } from '@testcontainers/postgresql';
import { GenericContainer, Wait, type StartedTestContainer } from 'testcontainers';
import { randomBytes } from 'node:crypto';
import type { TestProject } from 'vitest/node';

/**
 * Wspólne kontenery przebiegu: PostgreSQL, MinIO z kluczem KMS (SSE-S3 działa jak w produkcji)
 * i ClamAV z bazą sygnatur z obrazu. Każdy plik testów dostaje własną bazę i własny zasobnik.
 */
let postgres: StartedPostgreSqlContainer | undefined;
let minio: StartedTestContainer | undefined;
let clamav: StartedTestContainer | undefined;

export const MINIO_USER = 'nexus-test';
export const MINIO_PASSWORD = 'nexus-test-secret';

export async function setup(project: TestProject): Promise<void> {
  if (
    process.env.DOCKER_HOST === undefined &&
    process.env.XDG_RUNTIME_DIR !== undefined &&
    !process.env.CI
  ) {
    process.env.DOCKER_HOST = `unix://${process.env.XDG_RUNTIME_DIR}/podman/podman.sock`;
    process.env.TESTCONTAINERS_RYUK_DISABLED = 'true';
  }
  [postgres, minio, clamav] = await Promise.all([
    new PostgreSqlContainer('docker.io/library/postgres:17-alpine').start(),
    new GenericContainer('cgr.dev/chainguard/minio:latest')
      .withCommand(['server', '/tmp/data'])
      .withEnvironment({
        MINIO_ROOT_USER: MINIO_USER,
        MINIO_ROOT_PASSWORD: MINIO_PASSWORD,
        MINIO_KMS_SECRET_KEY: `nexus-test-key:${randomBytes(32).toString('base64')}`,
      })
      .withExposedPorts(9000)
      .withWaitStrategy(Wait.forHttp('/minio/health/ready', 9000))
      .start(),
    new GenericContainer('docker.io/clamav/clamav:stable')
      // Bez aktualizacji sygnatur z sieci — baza dołączona do obrazu wystarcza do wykrycia EICAR.
      .withEnvironment({ CLAMAV_NO_FRESHCLAMD: 'true', CLAMAV_NO_MILTERD: 'true' })
      .withExposedPorts(3310)
      .withWaitStrategy(Wait.forListeningPorts())
      .withStartupTimeout(240_000)
      .start(),
  ]);
  project.provide('postgresAdminUrl', postgres.getConnectionUri());
  project.provide('s3Endpoint', `http://${minio.getHost()}:${minio.getMappedPort(9000)}`);
  project.provide('clamavHost', clamav.getHost());
  project.provide('clamavPort', clamav.getMappedPort(3310));
}

export async function teardown(): Promise<void> {
  await Promise.all([postgres?.stop(), minio?.stop(), clamav?.stop()]);
}

declare module 'vitest' {
  export interface ProvidedContext {
    postgresAdminUrl: string;
    s3Endpoint: string;
    clamavHost: string;
    clamavPort: number;
  }
}
