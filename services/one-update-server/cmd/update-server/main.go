// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-update-server/cmd/update-server/main.go
// Responsibility:   Implements main.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// update-server — serwer aktualizacji Nexus One (Omaha 4 + CUP-ECDSA, ADR-0007).
//
// Konfiguracja ze zmiennych środowiskowych:
//
//	PORT                   port HTTP (domyślnie 8080)
//	CATALOG_PATH           plik katalogu wydań JSON (wymagany)
//	CUP_PRIVATE_KEY_PATH   klucz prywatny EC P-256 w PEM (wymagany)
//	CUP_KEY_VERSION        wersja klucza wkompilowana w klienta (wymagana, > 0)
//	CATALOG_RELOAD_SECONDS okres sprawdzania zmian katalogu (domyślnie 30)
//
// Argument `healthcheck` sprawdza /health/live działającej instancji (HEALTHCHECK obrazu bez powłoki).
// Argument `catalog` (publish, rollout) zmienia katalog wydań w potoku CI.
package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"strconv"
	"syscall"
	"time"

	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/cup"
	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/server"
)

func main() {
	logger := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo})).
		With("service", "nexus-update-server")
	if len(os.Args) > 1 && os.Args[1] == "catalog" {
		if err := catalogCommand(os.Args[2:], os.Stdout); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		return
	}
	if len(os.Args) > 1 && os.Args[1] == "healthcheck" {
		if err := probe("http://127.0.0.1:" + env("PORT", "8080") + "/health/live"); err != nil {
			logger.Error("healthcheck", "error", err)
			os.Exit(1)
		}
		return
	}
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

// Funkcja probe zwraca błąd, gdy punkt zdrowia nie odpowiada kodem 200 w ciągu 3 sekund.
func probe(url string) error {
	client := &http.Client{Timeout: 3 * time.Second}
	response, err := client.Get(url)
	if err != nil {
		return err
	}
	defer response.Body.Close()
	if response.StatusCode != http.StatusOK {
		return fmt.Errorf("status %d", response.StatusCode)
	}
	return nil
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

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
