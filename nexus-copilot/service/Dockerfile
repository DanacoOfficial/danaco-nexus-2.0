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

FROM docker.io/library/node:24-bookworm-slim
# Środowisko uruchomieniowe nie potrzebuje menedżerów pakietów: usunięcie npm i corepack zmniejsza obraz
# i eliminuje ich zależności z powierzchni ataku.
RUN rm -rf /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/corepack \
      /usr/local/bin/npm /usr/local/bin/npx /usr/local/bin/corepack
ENV NODE_ENV=production PORT=8080
WORKDIR /app/service
COPY --from=production-dependencies /workspace/node_modules /app/node_modules
COPY --from=production-dependencies /workspace/service/node_modules ./node_modules
COPY --from=build /workspace/service/dist ./dist
COPY --from=build /workspace/service/drizzle ./drizzle
COPY service/package.json ./package.json
USER node
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD ["node", "-e", "fetch('http://127.0.0.1:8080/health/live').then(r=>process.exit(r.ok?0:1),()=>process.exit(1))"]
CMD ["node", "dist/main.js"]
