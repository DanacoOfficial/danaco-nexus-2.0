# Obraz usługi nexus-assistant. Kontekst budowy: katalog główny repozytorium (workspace pnpm).
# Etap budowy kompiluje TypeScript; osobny etap instaluje wyłącznie zależności produkcyjne.
# Obraz końcowy działa jako użytkownik bez uprawnień, bez narzędzi budowania i kodu TypeScript.
# Ten sam obraz uruchamia zadanie konserwacyjne: `node dist/maintenance.js` (CronJob).
FROM docker.io/library/node:24-bookworm-slim AS base
ENV PNPM_HOME=/pnpm PATH=/pnpm:$PATH
RUN corepack enable && corepack prepare pnpm@12.4.2 --activate
WORKDIR /workspace
COPY pnpm-lock.yaml pnpm-workspace.yaml package.json ./
COPY service/package.json service/
COPY packages/api-client/package.json packages/api-client/

FROM base AS build
RUN pnpm install --frozen-lockfile --filter @nexus/assistant-service...
COPY service/ service/
RUN pnpm --filter @nexus/assistant-service build

FROM base AS production-dependencies
RUN pnpm install --frozen-lockfile --prod --filter @nexus/assistant-service...

# Środowisko uruchomieniowe distroless: sam Node.js bez powłoki, menedżera pakietów i narzędzi systemu
# (bez podatności pakietów Debiana, których usługa nie używa); użytkownik nonroot (65532).
FROM gcr.io/distroless/nodejs24-debian13:nonroot
ENV NODE_ENV=production PORT=8080
WORKDIR /app/service
COPY --from=production-dependencies /workspace/node_modules /app/node_modules
COPY --from=production-dependencies /workspace/service/node_modules ./node_modules
COPY --from=build /workspace/service/dist ./dist
COPY --from=build /workspace/service/drizzle ./drizzle
COPY service/package.json ./package.json
USER 65532:65532
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD ["/nodejs/bin/node", "-e", "fetch('http://127.0.0.1:8080/health/live').then(r=>process.exit(r.ok?0:1),()=>process.exit(1))"]
# Punkt wejścia obrazu to /nodejs/bin/node.
CMD ["dist/main.js"]
