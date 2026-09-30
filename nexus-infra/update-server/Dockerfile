# Obraz serwera aktualizacji Nexus One (Omaha 4 + CUP-ECDSA). Binarka statyczna bez powłoki w obrazie końcowym.
FROM docker.io/library/golang:1.26-bookworm AS build
WORKDIR /src
COPY go.mod ./
COPY cmd ./cmd
COPY internal ./internal
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /out/update-server ./cmd/update-server

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/update-server /usr/local/bin/update-server
USER nonroot
EXPOSE 8080
ENTRYPOINT ["/usr/local/bin/update-server"]
