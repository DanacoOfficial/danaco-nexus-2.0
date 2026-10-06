package main

import (
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestProbe(t *testing.T) {
	healthy := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {}))
	defer healthy.Close()
	if err := probe(healthy.URL); err != nil {
		t.Fatalf("zdrowa instancja: %v", err)
	}
	failing := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusServiceUnavailable)
	}))
	defer failing.Close()
	if err := probe(failing.URL); err == nil {
		t.Fatal("oczekiwano błędu dla 503")
	}
	failing.Close()
	if err := probe(failing.URL); err == nil {
		t.Fatal("oczekiwano błędu połączenia")
	}
}
