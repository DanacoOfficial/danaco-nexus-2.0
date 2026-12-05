// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-update-server/internal/catalog/publish_test.go
// Responsibility:   Implements publish_test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
package catalog_test

import (
	"crypto/sha256"
	"encoding/hex"
	"os"
	"path/filepath"
	"testing"

	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/catalog"
)

func release(version string, rollout int) catalog.Release {
	return catalog.Release{
		Version: version, Platform: "linux", Arch: "x64", Rollout: rollout, RunPath: "install.sh",
		Full: catalog.Package{URL: "https://dl.test/" + version, Size: 10, SHA256: hash("e")},
	}
}

func TestPublishCreatesAppAndReplacesRelease(t *testing.T) {
	c := &catalog.Catalog{}
	if err := c.Publish("{app}", "beta", release("2.0.0", 10)); err != nil {
		t.Fatal(err)
	}
	if err := c.Publish("{APP}", "beta", release("2.0.1", 5)); err != nil {
		t.Fatal(err)
	}
	// Ponowna publikacja tej samej wersji zastępuje wpis zamiast go dublować.
	fixed := release("2.0.1", 50)
	fixed.Full.SHA256 = hash("f")
	if err := c.Publish("{app}", "beta", fixed); err != nil {
		t.Fatal(err)
	}
	releases := c.Apps[0].Channels["beta"]
	if len(c.Apps) != 1 || len(releases) != 2 || releases[1].Full.SHA256 != hash("f") || releases[1].Rollout != 50 {
		t.Fatalf("katalog po publikacji: %+v", c.Apps)
	}
}

func TestPublishKeepsCatalogOnInvalidRelease(t *testing.T) {
	loaded, err := catalog.Load(write(t, validJSON()))
	if err != nil {
		t.Fatal(err)
	}
	bad := release("2.0.0", 100)
	bad.Full.SHA256 = "zly"
	if err := loaded.Publish("{app}", "stable", bad); err == nil {
		t.Fatal("wydanie bez poprawnego SHA-256 przyjęte")
	}
	if err := loaded.Publish("{app}", "nightly", release("2.0.0", 100)); err == nil {
		t.Fatal("nieznany kanał przyjęty")
	}
	if len(loaded.Apps[0].Channels) != 1 || len(loaded.Apps[0].Channels["stable"]) != 1 {
		t.Fatalf("katalog zmieniony mimo błędu: %+v", loaded.Apps[0].Channels)
	}
	// Aplikacja bez mapy kanałów (na przykład z ręcznie zapisanego pliku) też przyjmuje wydanie.
	bare := &catalog.Catalog{Apps: []catalog.App{{AppID: "{bare}"}}}
	if err := bare.Publish("{bare}", "dev", release("3.0.0", 100)); err != nil {
		t.Fatal(err)
	}
}

func TestSetRollout(t *testing.T) {
	loaded, err := catalog.Load(write(t, validJSON()))
	if err != nil {
		t.Fatal(err)
	}
	if err := loaded.SetRollout("{app}", "stable", "1.2.3", "linux", "x64", 0); err != nil {
		t.Fatal(err)
	}
	if loaded.Apps[0].Channels["stable"][0].Rollout != 0 {
		t.Fatal("rollout nie zmieniony")
	}
	for name, call := range map[string]func() error{
		"aplikacja": func() error { return loaded.SetRollout("{inna}", "stable", "1.2.3", "linux", "x64", 5) },
		"wydanie":   func() error { return loaded.SetRollout("{app}", "stable", "9.9.9", "linux", "x64", 5) },
		"zakres":    func() error { return loaded.SetRollout("{app}", "stable", "1.2.3", "linux", "x64", 101) },
	} {
		if call() == nil {
			t.Errorf("%s: oczekiwany błąd", name)
		}
	}
	if loaded.Apps[0].Channels["stable"][0].Rollout != 0 {
		t.Fatal("błędny rollout zmienił katalog")
	}
}

func TestSaveAndLoadOrEmpty(t *testing.T) {
	path := filepath.Join(t.TempDir(), "catalog.json")
	empty, err := catalog.LoadOrEmpty(path)
	if err != nil || len(empty.Apps) != 0 {
		t.Fatalf("pusty katalog: %+v %v", empty, err)
	}
	if err := empty.Save(path); err == nil {
		t.Fatal("zapisano katalog bez aplikacji")
	}
	if err := empty.Publish("{app}", "stable", release("1.0.0", 100)); err != nil {
		t.Fatal(err)
	}
	if err := empty.Save(path); err != nil {
		t.Fatal(err)
	}
	loaded, err := catalog.LoadOrEmpty(path)
	if err != nil || loaded.Apps[0].Channels["stable"][0].Version != "1.0.0" {
		t.Fatalf("po zapisie: %+v %v", loaded, err)
	}
	if err := empty.Save(filepath.Join(t.TempDir(), "brak", "catalog.json")); err == nil {
		t.Fatal("zapis do nieistniejącego katalogu")
	}
	entries, _ := os.ReadDir(filepath.Dir(path))
	if len(entries) != 1 {
		t.Fatalf("pozostały pliki tymczasowe: %v", entries)
	}
}

func TestDescribeFile(t *testing.T) {
	path := filepath.Join(t.TempDir(), "pakiet.crx3")
	content := []byte("pakiet Nexus One")
	if err := os.WriteFile(path, content, 0o600); err != nil {
		t.Fatal(err)
	}
	size, sum, err := catalog.DescribeFile(path)
	expected := sha256.Sum256(content)
	if err != nil || size != int64(len(content)) || sum != hex.EncodeToString(expected[:]) {
		t.Fatalf("opis pakietu: %d %s %v", size, sum, err)
	}
	if _, _, err := catalog.DescribeFile(filepath.Join(t.TempDir(), "brak")); err == nil {
		t.Fatal("brak pliku")
	}
	if _, _, err := catalog.DescribeFile(t.TempDir()); err == nil {
		t.Fatal("katalog zamiast pliku")
	}
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
