// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-update-server/cmd/update-server/catalog_cmd_test.go
// Responsibility:   Implements catalog_cmd_test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
package main

import (
	"bytes"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/catalog"
)

func TestCatalogCommandPublishAndRollout(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "catalog.json")
	pkg := filepath.Join(dir, "nexus-one.crx3")
	if err := os.WriteFile(pkg, []byte("pakiet"), 0o600); err != nil {
		t.Fatal(err)
	}
	var out bytes.Buffer
	common := []string{"--catalog", path, "--app", "{nexus}", "--channel", "beta", "--version", "154.0.1",
		"--platform", "linux", "--arch", "x64"}
	publish := append(append([]string{"publish"}, common...),
		"--url", "https://dl.test/nexus-one.crx3", "--file", pkg, "--run-path", "install.sh", "--rollout", "10")
	if err := catalogCommand(publish, &out); err != nil {
		t.Fatal(err)
	}
	if err := catalogCommand(append(append([]string{"rollout"}, common...), "--rollout", "100"), &out); err != nil {
		t.Fatal(err)
	}
	loaded, err := catalog.Load(path)
	if err != nil {
		t.Fatal(err)
	}
	release := loaded.Apps[0].Channels["beta"][0]
	if release.Rollout != 100 || release.Full.Size != 6 || len(release.Full.SHA256) != 64 {
		t.Fatalf("wydanie: %+v", release)
	}
	if !strings.Contains(out.String(), "rollout 100%") {
		t.Fatalf("komunikat: %s", out.String())
	}
}

func TestCatalogCommandErrors(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "catalog.json")
	common := []string{"--catalog", path, "--app", "{nexus}", "--channel", "stable", "--version", "1.0",
		"--platform", "linux", "--arch", "x64"}
	broken := filepath.Join(dir, "broken.json")
	if err := os.WriteFile(broken, []byte("{"), 0o600); err != nil {
		t.Fatal(err)
	}
	var out bytes.Buffer
	for name, args := range map[string][]string{
		"brak podpolecenia":   nil,
		"nieznana flaga":      {"publish", "--nieznana"},
		"brak wymaganych":     {"publish", "--catalog", path},
		"nieznane polecenie":  append([]string{"remove"}, common...),
		"brak pakietu":        append(append([]string{"publish"}, common...), "--file", filepath.Join(dir, "brak")),
		"niepełne wydanie":    append(append([]string{"publish"}, common...), "--url", "https://dl.test/a"),
		"rollout bez wydania": append(append([]string{"rollout"}, common...), "--rollout", "5"),
		"uszkodzony katalog": {"rollout", "--catalog", broken, "--app", "{nexus}", "--channel", "stable",
			"--version", "1.0", "--platform", "linux", "--arch", "x64"},
	} {
		if err := catalogCommand(args, &out); err == nil {
			t.Errorf("%s: oczekiwany błąd", name)
		}
	}
	if _, err := os.Stat(path); !os.IsNotExist(err) {
		t.Fatal("błędne polecenia zapisały katalog")
	}
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
