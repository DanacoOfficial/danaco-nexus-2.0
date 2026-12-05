// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-update-server/internal/server/server.go
// Responsibility:   Implements server.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Package server składa serwer HTTP aktualizacji: trasy Omaha, sondy, metryki i przeładowanie katalogu.
package server

import (
	"log/slog"
	"net/http"
	"os"
	"sync"
	"time"

	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/catalog"
	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/cup"
	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/omaha"
)

// CatalogStore trzyma bieżący katalog i przeładowuje go po zmianie pliku; błędny plik nie zastępuje poprawnego.
type CatalogStore struct {
	path    string
	logger  *slog.Logger
	mu      sync.RWMutex
	current *catalog.Catalog
	modTime time.Time
}

func NewCatalogStore(path string, logger *slog.Logger) (*CatalogStore, error) {
	store := &CatalogStore{path: path, logger: logger}
	if err := store.Reload(); err != nil {
		return nil, err
	}
	return store, nil
}

// Reload wczytuje katalog, jeżeli plik zmienił się od ostatniego wczytania.
func (s *CatalogStore) Reload() error {
	info, err := os.Stat(s.path)
	if err != nil {
		return err
	}
	s.mu.RLock()
	unchanged := s.current != nil && info.ModTime().Equal(s.modTime)
	s.mu.RUnlock()
	if unchanged {
		return nil
	}
	loaded, err := catalog.Load(s.path)
	if err != nil {
		return err
	}
	s.mu.Lock()
	s.current, s.modTime = loaded, info.ModTime()
	s.mu.Unlock()
	s.logger.Info("wczytano katalog wydań", "path", s.path, "apps", len(loaded.Apps))
	return nil
}

func (s *CatalogStore) Current() *catalog.Catalog {
	s.mu.RLock()
	defer s.mu.RUnlock()
	return s.current
}

// Watch przeładowuje katalog co `interval`, aż do zamknięcia `stop`.
func (s *CatalogStore) Watch(interval time.Duration, stop <-chan struct{}) {
	ticker := time.NewTicker(interval)
	defer ticker.Stop()
	for {
		select {
		case <-stop:
			return
		case <-ticker.C:
			if err := s.Reload(); err != nil {
				s.logger.Error("katalog wydań nie został przeładowany", "error", err)
			}
		}
	}
}

// New buduje obsługę tras serwera.
func New(store *CatalogStore, signer *cup.Signer, logger *slog.Logger) http.Handler {
	metrics := &omaha.Metrics{}
	mux := http.NewServeMux()
	mux.Handle("/service/update2/json", &omaha.Handler{
		Catalog: store.Current,
		Signer:  signer,
		Logger:  logger,
		Metrics: metrics,
		Now:     time.Now,
	})
	mux.HandleFunc("GET /health/live", func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"status":"ok"}`))
	})
	mux.HandleFunc("GET /health/ready", func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		if store.Current() == nil {
			w.WriteHeader(http.StatusServiceUnavailable)
			_, _ = w.Write([]byte(`{"status":"unavailable"}`))
			return
		}
		_, _ = w.Write([]byte(`{"status":"ok"}`))
	})
	mux.HandleFunc("GET /metrics", func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "text/plain; version=0.0.4")
		metrics.WriteMetrics(w)
	})
	return mux
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
