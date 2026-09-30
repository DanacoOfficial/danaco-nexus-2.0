// update-server — serwer aktualizacji Nexus One (Omaha 4 + CUP-ECDSA, ADR-0007).
//
// Konfiguracja ze zmiennych środowiskowych:
//
//	PORT                   port HTTP (domyślnie 8080)
//	CATALOG_PATH           plik katalogu wydań JSON (wymagany)
//	CUP_PRIVATE_KEY_PATH   klucz prywatny EC P-256 w PEM (wymagany)
//	CUP_KEY_VERSION        wersja klucza wkompilowana w klienta (wymagana, > 0)
//	CATALOG_RELOAD_SECONDS okres sprawdzania zmian katalogu (domyślnie 30)
package main

import (
	"context"
	"errors"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"strconv"
	"syscall"
	"time"

	"github.com/danaco/nexus-infra/update-server/internal/cup"
	"github.com/danaco/nexus-infra/update-server/internal/server"
)

func main() {
	logger := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo})).
		With("service", "nexus-update-server")
	if err := run(logger); err != nil {
		logger.Error("zatrzymanie", "error", err)
		os.Exit(1)
	}
}

func env(name, fallback string) string {
	if value := os.Getenv(name); value != "" {
		return value
	}
	return fallback
}

func run(logger *slog.Logger) error {
	catalogPath := os.Getenv("CATALOG_PATH")
	keyPath := os.Getenv("CUP_PRIVATE_KEY_PATH")
	keyVersion, err := strconv.Atoi(os.Getenv("CUP_KEY_VERSION"))
	if catalogPath == "" || keyPath == "" || err != nil {
		return errors.New("wymagane CATALOG_PATH, CUP_PRIVATE_KEY_PATH i CUP_KEY_VERSION")
	}
	reload, err := strconv.Atoi(env("CATALOG_RELOAD_SECONDS", "30"))
	if err != nil || reload <= 0 {
		return errors.New("CATALOG_RELOAD_SECONDS musi być dodatnią liczbą")
	}
	signer, err := cup.LoadSigner(keyPath, keyVersion)
	if err != nil {
		return err
	}
	store, err := server.NewCatalogStore(catalogPath, logger)
	if err != nil {
		return err
	}
	stop := make(chan struct{})
	go store.Watch(time.Duration(reload)*time.Second, stop)

	httpServer := &http.Server{
		Addr:              ":" + env("PORT", "8080"),
		Handler:           server.New(store, signer, logger),
		ReadHeaderTimeout: 10 * time.Second,
		ReadTimeout:       30 * time.Second,
		WriteTimeout:      30 * time.Second,
		IdleTimeout:       120 * time.Second,
	}
	ctx, cancel := signal.NotifyContext(context.Background(), syscall.SIGTERM, syscall.SIGINT)
	defer cancel()
	errs := make(chan error, 1)
	go func() {
		logger.Info("nasłuch", "addr", httpServer.Addr)
		errs <- httpServer.ListenAndServe()
	}()
	select {
	case err := <-errs:
		close(stop)
		return err
	case <-ctx.Done():
	}
	close(stop)
	shutdown, done := context.WithTimeout(context.Background(), 15*time.Second)
	defer done()
	return httpServer.Shutdown(shutdown)
}
