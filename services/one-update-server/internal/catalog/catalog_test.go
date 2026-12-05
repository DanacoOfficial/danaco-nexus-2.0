// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-update-server/internal/catalog/catalog_test.go
// Responsibility:   Implements catalog_test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
package catalog_test

import (
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/catalog"
)

const valid = `{"apps":[{"appId":"{app}","channels":{"stable":[
 {"version":"1.2.3","platform":"linux","arch":"x64","rollout":100,"runPath":"install.sh",
  "full":{"url":"https://dl.test/a","size":10,"sha256":"%s"},
  "diffs":[{"url":"https://dl.test/d","size":5,"sha256":"%s","format":"puff","fromVersion":"1.2.2","fromSha256":"%s","resultSha256":"%s"}]}]}}]}`

func hash(c string) string { return strings.Repeat(c, 64) }

func write(t *testing.T, content string) string {
	t.Helper()
	path := filepath.Join(t.TempDir(), "catalog.json")
	if err := os.WriteFile(path, []byte(content), 0o600); err != nil {
		t.Fatal(err)
	}
	return path
}

func validJSON() string {
	content := valid
	for _, value := range []string{hash("a"), hash("b"), hash("c"), hash("a")} {
		content = strings.Replace(content, "%s", value, 1)
	}
	return content
}

func TestLoadValid(t *testing.T) {
	loaded, err := catalog.Load(write(t, validJSON()))
	if err != nil {
		t.Fatal(err)
	}
	if len(loaded.Apps) != 1 || loaded.Apps[0].Channels["stable"][0].Diffs[0].Format != "puff" {
		t.Fatalf("katalog: %+v", loaded)
	}
}

func TestLoadErrors(t *testing.T) {
	if _, err := catalog.Load(filepath.Join(t.TempDir(), "brak.json")); err == nil {
		t.Fatal("brak pliku")
	}
	broken := map[string]string{
		"zły JSON":         "{",
		"brak aplikacji":   `{"apps":[]}`,
		"brak appId":       `{"apps":[{"channels":{}}]}`,
		"nieznany kanał":   strings.Replace(validJSON(), `"stable"`, `"nightly"`, 1),
		"zła wersja":       strings.Replace(validJSON(), `"version":"1.2.3"`, `"version":"v1"`, 1),
		"brak runPath":     strings.Replace(validJSON(), `"runPath":"install.sh"`, `"runPath":""`, 1),
		"rollout poza":     strings.Replace(validJSON(), `"rollout":100`, `"rollout":101`, 1),
		"zły adres":        strings.Replace(validJSON(), `"url":"https://dl.test/a"`, `"url":"ftp://x"`, 1),
		"zły skrót":        strings.Replace(validJSON(), `"size":10,"sha256":"`+hash("a")+`"`, `"size":10,"sha256":"xyz"`, 1),
		"zły format łatki": strings.Replace(validJSON(), `"format":"puff"`, `"format":"bsdiff"`, 1),
		"zły wynik łatki":  strings.Replace(validJSON(), `"resultSha256":"`+hash("a")+`"`, `"resultSha256":"`+hash("d")+`"`, 1),
		"zły adres łatki":  strings.Replace(validJSON(), `"url":"https://dl.test/d"`, `"url":"x"`, 1),
	}
	for name, content := range broken {
		t.Run(name, func(t *testing.T) {
			if _, err := catalog.Load(write(t, content)); err == nil {
				t.Fatal("oczekiwano błędu")
			}
		})
	}
}

func TestHelpers(t *testing.T) {
	for ap, want := range map[string]string{"": "stable", "beta": "beta", "x64-dev": "dev", "arm64-canary": "stable", "STABLE": "stable"} {
		if got := catalog.ChannelFromAP(ap); got != want {
			t.Fatalf("ChannelFromAP(%q) = %q", ap, got)
		}
	}
	if catalog.CompareVersions("1.10", "1.9") != 1 || catalog.CompareVersions("1.0", "1") != 0 || catalog.CompareVersions("1", "1.0.1") != -1 {
		t.Fatal("CompareVersions")
	}
	if !catalog.MatchesPrefix("154.0.1", "154.") || catalog.MatchesPrefix("1540.0", "154") || !catalog.MatchesPrefix("154", "154") {
		t.Fatal("MatchesPrefix")
	}
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
