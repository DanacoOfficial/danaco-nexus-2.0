// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-update-server/internal/omaha/handler_test.go
// Responsibility:   Implements handler_test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
package omaha_test

import (
	"bytes"
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/catalog"
	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/cup"
	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/omaha"
)

const appID = "{8a69d345-d564-463c-aff1-a69d9e530f96}"

func sha(b byte) string { return strings.Repeat(hex.EncodeToString([]byte{b}), 32) }

func testCatalog() *catalog.Catalog {
	full := func(version string, b byte) catalog.Package {
		return catalog.Package{URL: "https://dl.nexus.test/" + version + ".crx3", Size: 1000, SHA256: sha(b)}
	}
	return &catalog.Catalog{Apps: []catalog.App{{
		AppID: appID,
		Channels: map[string][]catalog.Release{
			"stable": {
				{Version: "154.0.8037.57", Platform: "win", Arch: "x64", Rollout: 100, Full: full("154.0.8037.57", 1), RunPath: "setup.exe"},
				{
					Version: "155.0.8100.10", Platform: "win", Arch: "x64", Rollout: 50, Full: full("155.0.8100.10", 2),
					RunPath: "setup.exe", RunArguments: "--update",
					Diffs: []catalog.Package{{
						URL: "https://dl.nexus.test/154-155.zucc", Size: 100, SHA256: sha(3), Format: "zucc",
						FromVersion: "154.0.8037.57", FromSHA256: sha(1), ResultSHA256: sha(2),
					}},
				},
			},
			"beta": {{Version: "156.0.8200.1", Platform: "mac", Arch: "arm64", Rollout: 100, Full: full("156.0.8200.1", 4), RunPath: "Nexus One.app"}},
		},
	}}}
}

func newHandler(t *testing.T) (*omaha.Handler, *ecdsa.PrivateKey) {
	t.Helper()
	key, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		t.Fatal(err)
	}
	current := testCatalog()
	if err := current.Validate(); err != nil {
		t.Fatal(err)
	}
	return &omaha.Handler{
		Catalog: func() *catalog.Catalog { return current },
		Signer:  cup.NewSigner(key, 7),
		Logger:  slog.New(slog.NewTextHandler(io.Discard, nil)),
		Metrics: &omaha.Metrics{},
		Now:     func() time.Time { return time.Date(2026, 9, 30, 12, 0, 0, 0, time.UTC) },
	}, key
}

func request(apps ...map[string]any) []byte {
	body, _ := json.Marshal(map[string]any{"request": map[string]any{
		"protocol": "4.0", "arch": "x64", "os": map[string]any{"platform": "win", "arch": "x64"}, "apps": apps,
	}})
	return body
}

func post(t *testing.T, h http.Handler, body []byte, query string) (*httptest.ResponseRecorder, omaha.Response) {
	t.Helper()
	recorder := httptest.NewRecorder()
	h.ServeHTTP(recorder, httptest.NewRequest(http.MethodPost, "/service/update2/json"+query, bytes.NewReader(body)))
	var response omaha.Response
	if recorder.Code == http.StatusOK {
		payload := recorder.Body.Bytes()
		if !bytes.HasPrefix(payload, []byte(omaha.XSSIPrefix)) {
			t.Fatalf("brak prefiksu XSSI: %q", payload)
		}
		if err := json.Unmarshal(payload[len(omaha.XSSIPrefix):], &response); err != nil {
			t.Fatal(err)
		}
	}
	return recorder, response
}

// Funkcja verifyLikeChromium odtwarza Cup::ValidateResponse z //components/client_update_protocol/cup.cc.
func verifyLikeChromium(t *testing.T, key *ecdsa.PrivateKey, requestBody, responseBody []byte, cup2key, proof string) bool {
	t.Helper()
	sigHex, hashHex, ok := strings.Cut(proof, ":")
	if !ok {
		return false
	}
	signature, err := hex.DecodeString(sigHex)
	if err != nil {
		return false
	}
	requestHash := sha256.Sum256(requestBody)
	if hex.EncodeToString(requestHash[:]) != hashHex {
		return false
	}
	responseHash := sha256.Sum256(responseBody)
	inner := sha256.New()
	inner.Write(requestHash[:])
	inner.Write(responseHash[:])
	inner.Write([]byte(cup2key))
	digest := sha256.Sum256(inner.Sum(nil))
	return ecdsa.VerifyASN1(&key.PublicKey, digest[:], signature)
}

func TestUpdateWithDiffAndCupProof(t *testing.T) {
	handler, key := newHandler(t)
	body := request(map[string]any{
		"appid": appID, "version": "154.0.8037.57", "ap": "x64-stable", "cohort": "nx1:10",
		"updatecheck": map[string]any{}, "ping": map[string]any{"r": 1},
	})
	cup2key := "7:bm9uY2U"
	recorder, response := post(t, handler, body, "?cup2key="+cup2key+"&cup2hreq=x")
	if recorder.Code != http.StatusOK {
		t.Fatalf("status %d: %s", recorder.Code, recorder.Body.String())
	}
	if !verifyLikeChromium(t, key, body, recorder.Body.Bytes(), cup2key, recorder.Header().Get(cup.HeaderName)) {
		t.Fatal("podpis CUP nie przechodzi weryfikacji klienta")
	}
	app := response.Response.Apps[0]
	if app.Cohort != "nx1:10" || app.CohortName != "stable" || app.Ping.Status != "ok" {
		t.Fatalf("kohorta/ping: %+v", app)
	}
	check := app.UpdateCheck
	if check.Status != "ok" || check.NextVersion != "155.0.8100.10" || len(check.Pipelines) != 2 {
		t.Fatalf("updatecheck: %+v", check)
	}
	diff := check.Pipelines[0]
	if diff.PipelineID != "diff_zucc" || diff.Operations[1].Type != "zucc" || diff.Operations[1].Previous.SHA256 != sha(1) ||
		diff.Operations[3].Type != "run" || diff.Operations[3].Arguments != "--update" {
		t.Fatalf("potok różnicowy: %+v", diff)
	}
	if check.Pipelines[1].PipelineID != "full" || check.Pipelines[1].Operations[0].URLs[0].URL != "https://dl.nexus.test/155.0.8100.10.crx3" {
		t.Fatalf("potok pełny: %+v", check.Pipelines[1])
	}
	if response.Response.DayStart.ElapsedDays != 7212 {
		t.Fatalf("daystart: %d", response.Response.DayStart.ElapsedDays)
	}
}

func TestRolloutPrefixRollbackAndChannels(t *testing.T) {
	handler, _ := newHandler(t)
	cases := []struct {
		name string
		app  map[string]any
		want string
	}{
		{"poza rolloutem 50%", map[string]any{"appid": appID, "version": "154.0.8037.57", "cohort": "nx1:70", "updatecheck": map[string]any{}}, "noupdate"},
		{"prefiks wersji docelowej", map[string]any{"appid": appID, "version": "150.0.1.1", "cohort": "nx1:1", "updatecheck": map[string]any{"targetversionprefix": "154."}}, "154.0.8037.57"},
		{"rollback dozwolony", map[string]any{"appid": appID, "version": "155.0.8100.10", "cohort": "nx1:1", "updatecheck": map[string]any{"targetversionprefix": "154", "rollback_allowed": true}}, "154.0.8037.57"},
		{"rollback niedozwolony", map[string]any{"appid": appID, "version": "155.0.8100.10", "cohort": "nx1:1", "updatecheck": map[string]any{"targetversionprefix": "154"}}, "noupdate"},
		{"aktualna wersja", map[string]any{"appid": appID, "version": "155.0.8100.10", "cohort": "nx1:1", "updatecheck": map[string]any{}}, "noupdate"},
		{"aktualizacje wyłączone", map[string]any{"appid": appID, "version": "1.0", "updatecheck": map[string]any{"updatedisabled": true}}, "noupdate"},
		{"nieznana aplikacja", map[string]any{"appid": "{00000000-0000-0000-0000-000000000000}", "version": "1.0", "updatecheck": map[string]any{}}, "noupdate"},
		{"kanał beta bez wydania dla win", map[string]any{"appid": appID, "version": "1.0", "ap": "beta", "updatecheck": map[string]any{}}, "noupdate"},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			_, response := post(t, handler, request(tc.app), "")
			check := response.Response.Apps[0].UpdateCheck
			got := check.Status
			if got == "ok" {
				got = check.NextVersion
			}
			if got != tc.want {
				t.Fatalf("oczekiwano %s, otrzymano %s", tc.want, got)
			}
		})
	}
	// Nowy klient dostaje kohortę z kubełkiem rolloutu.
	_, response := post(t, handler, request(map[string]any{"appid": appID, "version": "1.0", "updatecheck": map[string]any{}}), "")
	if !strings.HasPrefix(response.Response.Apps[0].Cohort, "nx1:") {
		t.Fatalf("kohorta: %q", response.Response.Apps[0].Cohort)
	}
	// Test wysyła sam ping bez sprawdzenia aktualizacji.
	_, response = post(t, handler, request(map[string]any{"appid": appID, "version": "1.0", "event": []map[string]any{{"eventtype": 3}}}), "")
	if response.Response.Apps[0].UpdateCheck != nil || response.Response.Apps[0].Ping.Status != "ok" {
		t.Fatalf("ping: %+v", response.Response.Apps[0])
	}
	var metrics bytes.Buffer
	handler.Metrics.WriteMetrics(&metrics)
	if !strings.Contains(metrics.String(), "nexus_update_offers_total 3") {
		t.Fatalf("metryki: %s", metrics.String())
	}
}

func TestRejectsBadRequests(t *testing.T) {
	handler, _ := newHandler(t)
	recorder := httptest.NewRecorder()
	handler.ServeHTTP(recorder, httptest.NewRequest(http.MethodGet, "/service/update2/json", nil))
	if recorder.Code != http.StatusMethodNotAllowed {
		t.Fatalf("GET: %d", recorder.Code)
	}
	for _, body := range [][]byte{[]byte("nie json"), []byte(`{"request":{"protocol":"3.1"}}`)} {
		recorder, _ := post(t, handler, body, "")
		if recorder.Code != http.StatusBadRequest {
			t.Fatalf("zły protokół: %d", recorder.Code)
		}
	}
	recorder, _ = post(t, handler, bytes.Repeat([]byte("a"), omaha.MaxRequestBytes+1), "")
	if recorder.Code != http.StatusRequestEntityTooLarge {
		t.Fatalf("za duże: %d", recorder.Code)
	}
	body := request(map[string]any{"appid": appID, "version": "1.0"})
	recorder, _ = post(t, handler, body, "?cup2key=9:abc")
	if recorder.Code != http.StatusForbidden {
		t.Fatalf("zła wersja klucza: %d", recorder.Code)
	}
	recorder, _ = post(t, handler, body, "?cup2key=zly")
	if recorder.Code != http.StatusBadRequest {
		t.Fatalf("zły cup2key: %d", recorder.Code)
	}
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
