import { spawn, type ChildProcess } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { GenericContainer, Wait, type StartedTestContainer } from 'testcontainers';

const portalDir = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const serviceDir = join(portalDir, '..', 'service');
const PORTAL_URL = 'http://localhost:4173';
const API_PORT = 18080;

async function waitFor(url: string, process: ChildProcess, timeoutMs = 60_000): Promise<void> {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (process.exitCode !== null)
      throw new Error(`Proces zakończył się kodem ${process.exitCode} przed startem ${url}`);
    try {
      if ((await fetch(url)).ok) return;
    } catch {
      // Serwer jeszcze nie nasłuchuje.
    }
    await new Promise((resolve) => setTimeout(resolve, 250));
  }
  throw new Error(`Przekroczono czas oczekiwania na ${url}`);
}

/** Proces w osobnej grupie — zakończenie grupy zatrzymuje także procesy potomne (np. serwer Vite). */
function start(
  command: string,
  args: string[],
  cwd: string,
  env: Record<string, string>,
): ChildProcess {
  return spawn(command, args, {
    cwd,
    env: { ...process.env, ...env },
    stdio: ['ignore', 'inherit', 'inherit'],
    detached: true,
  });
}

function stop(child: ChildProcess): void {
  if (child.pid !== undefined && child.exitCode === null) process.kill(-child.pid, 'SIGTERM');
}

async function assertPortFree(url: string): Promise<void> {
  const inUse = await fetch(url).then(
    () => true,
    () => false,
  );
  if (inUse) throw new Error(`${url} jest już zajęty — zatrzymaj poprzedni przebieg E2E`);
}

export default async function globalSetup(): Promise<() => Promise<void>> {
  await Promise.all([assertPortFree(PORTAL_URL), assertPortFree(`http://127.0.0.1:${API_PORT}`)]);
  if (
    process.env.DOCKER_HOST === undefined &&
    process.env.XDG_RUNTIME_DIR !== undefined &&
    !process.env.CI
  ) {
    process.env.DOCKER_HOST = `unix://${process.env.XDG_RUNTIME_DIR}/podman/podman.sock`;
    process.env.TESTCONTAINERS_RYUK_DISABLED = 'true';
  }
  const containers: StartedTestContainer[] = await Promise.all([
    new GenericContainer('docker.io/library/postgres:17-alpine')
      .withEnvironment({
        POSTGRES_USER: 'nexus',
        POSTGRES_PASSWORD: 'nexus',
        POSTGRES_DB: 'nexus_account',
      })
      .withExposedPorts(5432)
      .withWaitStrategy(Wait.forLogMessage(/database system is ready to accept connections/, 2))
      .start(),
    new GenericContainer('docker.io/library/redis:7-alpine').withExposedPorts(6379).start(),
    new GenericContainer('docker.io/axllent/mailpit:v1.31.3')
      .withExposedPorts(1025, 8025)
      .withWaitStrategy(Wait.forHttp('/readyz', 8025))
      .start(),
  ]);
  const [postgres, redis, mailpit] = containers as [
    StartedTestContainer,
    StartedTestContainer,
    StartedTestContainer,
  ];
  process.env.MAILPIT_API = `http://${mailpit.getHost()}:${mailpit.getMappedPort(8025)}/api/v1`;
  const processes: ChildProcess[] = [];
  const teardown = async () => {
    processes.forEach(stop);
    await Promise.all(containers.map((container) => container.stop()));
  };

  try {
    await startStack(processes, postgres, redis, mailpit);
  } catch (error) {
    await teardown();
    throw error;
  }
  return teardown;
}

async function startStack(
  processes: ChildProcess[],
  postgres: StartedTestContainer,
  redis: StartedTestContainer,
  mailpit: StartedTestContainer,
): Promise<void> {
  const service = start('node', ['dist/main.js'], serviceDir, {
    NODE_ENV: 'development',
    PORT: String(API_PORT),
    NEXUS_REGION: 'eu-central',
    PUBLIC_URL: PORTAL_URL,
    PORTAL_ORIGIN: PORTAL_URL,
    DATABASE_URL: `postgres://nexus:nexus@${postgres.getHost()}:${postgres.getMappedPort(5432)}/nexus_account`,
    REDIS_URL: `redis://${redis.getHost()}:${redis.getMappedPort(6379)}`,
    NEXUS_DATA_ENCRYPTION_KEYS: `e2e:${randomBytes(32).toString('base64')}`,
    SMTP_URL: `smtp://${mailpit.getHost()}:${mailpit.getMappedPort(1025)}`,
    MAIL_FROM: 'Nexus <no-reply@nexus.test>',
    WEBAUTHN_RP_ID: 'localhost',
    WEBAUTHN_ORIGINS: PORTAL_URL,
    CLOUD_INTERNAL_URL: 'http://127.0.0.1:1',
    PWNED_PASSWORDS_URL: 'disabled',
    LOG_LEVEL: 'warn',
  });
  processes.push(service);
  await waitFor(`http://127.0.0.1:${API_PORT}/health/ready`, service);

  const preview = start(
    join(portalDir, 'node_modules', '.bin', 'vite'),
    ['preview', '--port', '4173', '--strictPort'],
    portalDir,
    { ACCOUNT_API_URL: `http://127.0.0.1:${API_PORT}` },
  );
  processes.push(preview);
  await waitFor(PORTAL_URL, preview);
}
