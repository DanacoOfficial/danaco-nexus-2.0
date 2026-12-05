// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-update-server/internal/server/server_test.go
// Responsibility:   Implements server_test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
package server_test

import (
	"crypto/ecdsa"
	"crypto/ed25519"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/x509"
	"encoding/pem"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/cup"
	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/server"
)

func catalogJSON(version string) string {
	return `{"apps":[{"appId":"{app}","channels":{"stable":[{"version":"` + version + `","platform":"linux","arch":"x64",` +
		`"rollout":100,"runPath":"install.sh","full":{"url":"https://dl.test/a","size":10,"sha256":"` + strings.Repeat("a", 64) + `"}}]}}]}`
}

func logger() *slog.Logger { return slog.New(slog.NewTextHandler(io.Discard, nil)) }

func TestStoreReloadKeepsLastGoodCatalog(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "catalog.json")
	if _, err := server.NewCatalogStore(path, logger()); err == nil {
		t.Fatal("brak pliku katalogu")
	}
	if err := os.WriteFile(path, []byte(catalogJSON("1.0.0")), 0o600); err != nil {
		t.Fatal(err)
	}
	store, err := server.NewCatalogStore(path, logger())
	if err != nil {
		t.Fatal(err)
	}
	// Bez zmiany pliku nie dochodzi do ponownego wczytania.
	if err := store.Reload(); err != nil {
		t.Fatal(err)
	}
	later := time.Now().Add(2 * time.Second)
	if err := os.WriteFile(path, []byte("{zły"), 0o600); err != nil {
		t.Fatal(err)
	}
	_ = os.Chtimes(path, later, later)
	if err := store.Reload(); err == nil {
		t.Fatal("zły katalog powinien zwrócić błąd")
	}
	if store.Current().Apps[0].Channels["stable"][0].Version != "1.0.0" {
		t.Fatal("zły plik zastąpił poprawny katalog")
	}
	if err := os.WriteFile(path, []byte(catalogJSON("2.0.0")), 0o600); err != nil {
		t.Fatal(err)
	}
	later = later.Add(2 * time.Second)
	_ = os.Chtimes(path, later, later)
	stop := make(chan struct{})
	go store.Watch(10*time.Millisecond, stop)
	deadline := time.Now().Add(2 * time.Second)
	for store.Current().Apps[0].Channels["stable"][0].Version != "2.0.0" && time.Now().Before(deadline) {
		time.Sleep(10 * time.Millisecond)
	}
	close(stop)
	if store.Current().Apps[0].Channels["stable"][0].Version != "2.0.0" {
		t.Fatal("katalog nie został przeładowany")
	}
	_ = os.Remove(path)
	if err := store.Reload(); err == nil {
		t.Fatal("usunięty plik")
	}
}

func TestRoutes(t *testing.T) {
	path := filepath.Join(t.TempDir(), "catalog.json")
	if err := os.WriteFile(path, []byte(catalogJSON("1.0.0")), 0o600); err != nil {
		t.Fatal(err)
	}
	store, err := server.NewCatalogStore(path, logger())
	if err != nil {
		t.Fatal(err)
	}
	key, _ := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	handler := server.New(store, cup.NewSigner(key, 1), logger())
	for route, want := range map[string]string{"/health/live": `"ok"`, "/health/ready": `"ok"`, "/metrics": "nexus_update_requests_total 0"} {
		recorder := httptest.NewRecorder()
		handler.ServeHTTP(recorder, httptest.NewRequest(http.MethodGet, route, nil))
		if recorder.Code != http.StatusOK || !strings.Contains(recorder.Body.String(), want) {
			t.Fatalf("%s: %d %s", route, recorder.Code, recorder.Body.String())
		}
	}
	empty := server.New(&server.CatalogStore{}, cup.NewSigner(key, 1), logger())
	recorder := httptest.NewRecorder()
	empty.ServeHTTP(recorder, httptest.NewRequest(http.MethodGet, "/health/ready", nil))
	if recorder.Code != http.StatusServiceUnavailable {
		t.Fatalf("gotowość bez katalogu: %d", recorder.Code)
	}
}

func TestLoadSigner(t *testing.T) {
	dir := t.TempDir()
	key, _ := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	pkcs8, _ := x509.MarshalPKCS8PrivateKey(key)
	sec1, _ := x509.MarshalECPrivateKey(key)
	write := func(name string, data []byte) string {
		path := filepath.Join(dir, name)
		_ = os.WriteFile(path, data, 0o600)
		return path
	}
	for _, path := range []string{
		write("pkcs8.pem", pem.EncodeToMemory(&pem.Block{Type: "PRIVATE KEY", Bytes: pkcs8})),
		write("sec1.pem", pem.EncodeToMemory(&pem.Block{Type: "EC PRIVATE KEY", Bytes: sec1})),
	} {
		signer, err := cup.LoadSigner(path, 3)
		if err != nil {
			t.Fatal(err)
		}
		if der, err := signer.PublicKeyDER(); err != nil || len(der) == 0 {
			t.Fatal("klucz publiczny")
		}
	}
	rsaLike, _ := x509.MarshalPKCS8PrivateKey(mustEd25519())
	for name, path := range map[string]string{
		"brak pliku": filepath.Join(dir, "brak.pem"),
		"brak PEM":   write("tekst.pem", []byte("tekst")),
		"nie EC":     write("ed.pem", pem.EncodeToMemory(&pem.Block{Type: "PRIVATE KEY", Bytes: rsaLike})),
		"zły DER":    write("zly.pem", pem.EncodeToMemory(&pem.Block{Type: "EC PRIVATE KEY", Bytes: []byte{1, 2}})),
	} {
		if _, err := cup.LoadSigner(path, 1); err == nil {
			t.Fatalf("%s: oczekiwano błędu", name)
		}
	}
	if _, err := cup.LoadSigner(write("ok.pem", pem.EncodeToMemory(&pem.Block{Type: "PRIVATE KEY", Bytes: pkcs8})), 0); err == nil {
		t.Fatal("wersja klucza 0")
	}
	if proof, err := cup.NewSigner(key, 1).Proof([]byte("a"), []byte("b"), ""); err != nil || proof != "" {
		t.Fatal("brak cup2key — brak podpisu")
	}
}

func mustEd25519() ed25519.PrivateKey {
	_, private, _ := ed25519.GenerateKey(rand.Reader)
	return private
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
