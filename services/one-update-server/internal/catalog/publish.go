// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-update-server/internal/catalog/publish.go
// Responsibility:   Implements publish.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
package catalog

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
)

// Publish dodaje wydanie do kanału aplikacji albo zastępuje wydanie tej samej wersji, platformy i architektury
// (ponowna publikacja po poprawce pakietu). Brakująca aplikacja jest tworzona. Katalog po zmianie musi przejść
// walidację — inaczej pozostaje bez zmian.
func (c *Catalog) Publish(appID, channel string, release Release) error {
	next := c.clone()
	app := next.app(appID)
	if app == nil {
		next.Apps = append(next.Apps, App{AppID: appID, Channels: map[string][]Release{}})
		app = &next.Apps[len(next.Apps)-1]
	}
	if app.Channels == nil {
		app.Channels = map[string][]Release{}
	}
	releases := app.Channels[channel]
	replaced := false
	for i := range releases {
		if sameTarget(releases[i], release) {
			releases[i] = release
			replaced = true
		}
	}
	if !replaced {
		releases = append(releases, release)
	}
	app.Channels[channel] = releases
	if err := next.Validate(); err != nil {
		return err
	}
	*c = *next
	return nil
}

// SetRollout zmienia odsetek rolloutu wydania (0 wstrzymuje wydanie bez usuwania go z katalogu).
func (c *Catalog) SetRollout(appID, channel, version, platform, arch string, rollout int) error {
	next := c.clone()
	app := next.app(appID)
	if app == nil {
		return fmt.Errorf("brak aplikacji %s", appID)
	}
	found := false
	for i, release := range app.Channels[channel] {
		if release.Version == version && release.Platform == platform && release.Arch == arch {
			app.Channels[channel][i].Rollout = rollout
			found = true
		}
	}
	if !found {
		return fmt.Errorf("brak wydania %s %s/%s w kanale %s", version, platform, arch, channel)
	}
	if err := next.Validate(); err != nil {
		return err
	}
	*c = *next
	return nil
}

// Save zapisuje katalog atomowo (plik tymczasowy w tym samym katalogu i zmiana nazwy): serwer przeładowujący
// katalog nigdy nie widzi pliku zapisanego częściowo.
func (c *Catalog) Save(path string) error {
	if err := c.Validate(); err != nil {
		return err
	}
	data, err := json.MarshalIndent(c, "", "  ")
	if err != nil {
		return err
	}
	tmp, err := os.CreateTemp(filepath.Dir(path), ".catalog-*.json")
	if err != nil {
		return fmt.Errorf("zapis katalogu: %w", err)
	}
	defer os.Remove(tmp.Name())
	if _, err := tmp.Write(append(data, '\n')); err != nil {
		tmp.Close()
		return fmt.Errorf("zapis katalogu: %w", err)
	}
	if err := tmp.Close(); err != nil {
		return fmt.Errorf("zapis katalogu: %w", err)
	}
	if err := os.Chmod(tmp.Name(), 0o644); err != nil {
		return fmt.Errorf("zapis katalogu: %w", err)
	}
	return os.Rename(tmp.Name(), path)
}

// LoadOrEmpty wczytuje katalog; brak pliku oznacza pusty katalog (pierwsza publikacja).
func LoadOrEmpty(path string) (*Catalog, error) {
	if _, err := os.Stat(path); os.IsNotExist(err) {
		return &Catalog{}, nil
	}
	return Load(path)
}

// DescribeFile zwraca rozmiar i SHA-256 pakietu z dysku (CI publikuje artefakt, który właśnie zbudował).
func DescribeFile(path string) (int64, string, error) {
	file, err := os.Open(path)
	if err != nil {
		return 0, "", err
	}
	defer file.Close()
	hash := sha256.New()
	size, err := io.Copy(hash, file)
	if err != nil {
		return 0, "", err
	}
	return size, hex.EncodeToString(hash.Sum(nil)), nil
}

func sameTarget(a, b Release) bool {
	return a.Version == b.Version && a.Platform == b.Platform && a.Arch == b.Arch
}

func (c *Catalog) app(appID string) *App {
	for i := range c.Apps {
		if strings.EqualFold(c.Apps[i].AppID, appID) {
			return &c.Apps[i]
		}
	}
	return nil
}

// Metoda clone kopiuje katalog głęboko — zmiana, która nie przejdzie walidacji, nie dotyka oryginału.
func (c *Catalog) clone() *Catalog {
	next := &Catalog{Apps: make([]App, len(c.Apps))}
	for i, app := range c.Apps {
		channels := make(map[string][]Release, len(app.Channels))
		for name, releases := range app.Channels {
			copied := make([]Release, len(releases))
			for j, release := range releases {
				release.Diffs = append([]Package(nil), release.Diffs...)
				copied[j] = release
			}
			channels[name] = copied
		}
		next.Apps[i] = App{AppID: app.AppID, Channels: channels}
	}
	return next
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
