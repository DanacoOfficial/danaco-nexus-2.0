// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-update-server/internal/catalog/catalog.go
// Responsibility:   Implements catalog.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Package catalog opisuje wydania przeglądarki publikowane przez CI: aplikacje, kanały, wersje, platformy,
// pakiety pełne i różnicowe oraz odsetek rolloutu. Katalog jest plikiem JSON w magazynie pakietów, przeładowywanym
// bez restartu serwera.
package catalog

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"regexp"
	"sort"
	"strings"
)

// Package to jeden artefakt aktualizacji (CRX3 z instalatorem albo łatka różnicowa).
type Package struct {
	URL    string `json:"url"`
	Size   int64  `json:"size"`
	SHA256 string `json:"sha256"`
	// Pole zawiera format łatki różnicowej: "zucc" (zucchini) albo "puff" (puffin); dla pakietu pełnego jest puste.
	Format string `json:"format,omitempty"`
	// Pole zawiera wersję źródłową łatki różnicowej i skrót jej pakietu pełnego (weryfikacja wejścia łatki).
	FromVersion  string `json:"fromVersion,omitempty"`
	FromSHA256   string `json:"fromSha256,omitempty"`
	ResultSHA256 string `json:"resultSha256,omitempty"`
}

// Release to wersja dla jednej platformy i architektury w kanale.
type Release struct {
	Version  string    `json:"version"`
	Platform string    `json:"platform"`
	Arch     string    `json:"arch"`
	Rollout  int       `json:"rollout"`
	Full     Package   `json:"full"`
	Diffs    []Package `json:"diffs,omitempty"`
	// Pole zawiera polecenie instalatora z pakietu CRX3 (operacja "run").
	RunPath      string `json:"runPath"`
	RunArguments string `json:"runArguments,omitempty"`
}

// App to aplikacja zarządzana przez updater (identyfikator GUID).
type App struct {
	AppID    string               `json:"appId"`
	Channels map[string][]Release `json:"channels"`
}

type Catalog struct {
	Apps []App `json:"apps"`
}

var (
	versionPattern = regexp.MustCompile(`^\d+(\.\d+){0,3}$`)
	sha256Pattern  = regexp.MustCompile(`^[0-9a-f]{64}$`)
	// Kanały wydań (ADR-0007): atrybut `ap` klienta wybiera kanał.
	KnownChannels = []string{"stable", "beta", "dev"}
)

// Load wczytuje i waliduje katalog — błędny plik nie zastępuje poprawnego katalogu w pamięci.
func Load(path string) (*Catalog, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, fmt.Errorf("odczyt katalogu: %w", err)
	}
	var catalog Catalog
	if err := json.Unmarshal(data, &catalog); err != nil {
		return nil, fmt.Errorf("katalog JSON: %w", err)
	}
	if err := catalog.Validate(); err != nil {
		return nil, err
	}
	return &catalog, nil
}

func validatePackage(pkg Package, where string) error {
	if !strings.HasPrefix(pkg.URL, "https://") && !strings.HasPrefix(pkg.URL, "http://") {
		return fmt.Errorf("%s: nieprawidłowy adres pakietu", where)
	}
	if pkg.Size <= 0 || !sha256Pattern.MatchString(pkg.SHA256) {
		return fmt.Errorf("%s: wymagany rozmiar i SHA-256 pakietu", where)
	}
	return nil
}

// Validate sprawdza spójność katalogu: wersje, skróty, kanały, rollout i łatki różnicowe.
func (c *Catalog) Validate() error {
	if len(c.Apps) == 0 {
		return errors.New("katalog nie zawiera aplikacji")
	}
	for _, app := range c.Apps {
		if app.AppID == "" {
			return errors.New("aplikacja bez appId")
		}
		for channel, releases := range app.Channels {
			if !isKnownChannel(channel) {
				return fmt.Errorf("%s: nieznany kanał %q", app.AppID, channel)
			}
			for i, release := range releases {
				where := fmt.Sprintf("%s/%s/%d", app.AppID, channel, i)
				if !versionPattern.MatchString(release.Version) {
					return fmt.Errorf("%s: nieprawidłowa wersja %q", where, release.Version)
				}
				if release.Platform == "" || release.Arch == "" || release.RunPath == "" {
					return fmt.Errorf("%s: wymagane platform, arch i runPath", where)
				}
				if release.Rollout < 0 || release.Rollout > 100 {
					return fmt.Errorf("%s: rollout poza zakresem 0–100", where)
				}
				if err := validatePackage(release.Full, where+"/full"); err != nil {
					return err
				}
				for j, diff := range release.Diffs {
					dw := fmt.Sprintf("%s/diff/%d", where, j)
					if err := validatePackage(diff, dw); err != nil {
						return err
					}
					if (diff.Format != "zucc" && diff.Format != "puff") || !versionPattern.MatchString(diff.FromVersion) ||
						!sha256Pattern.MatchString(diff.FromSHA256) || diff.ResultSHA256 != release.Full.SHA256 {
						return fmt.Errorf("%s: łatka wymaga format zucc/puff, fromVersion, fromSha256 i resultSha256 = SHA-256 pakietu pełnego", dw)
					}
				}
			}
		}
	}
	return nil
}

func isKnownChannel(channel string) bool {
	for _, known := range KnownChannels {
		if channel == known {
			return true
		}
	}
	return false
}

// ChannelFromAP odczytuje kanał z atrybutu `ap` (na przykład "stable", "x64-beta", "arm64-dev"); domyślnie stable.
func ChannelFromAP(ap string) string {
	value := strings.ToLower(ap)
	if i := strings.LastIndex(value, "-"); i >= 0 {
		value = value[i+1:]
	}
	if isKnownChannel(value) {
		return value
	}
	return "stable"
}

// CompareVersions porównuje wersje liczbowo po segmentach (brakujące segmenty = 0).
func CompareVersions(a, b string) int {
	as, bs := strings.Split(a, "."), strings.Split(b, ".")
	for i := 0; i < len(as) || i < len(bs); i++ {
		var x, y int
		if i < len(as) {
			fmt.Sscanf(as[i], "%d", &x)
		}
		if i < len(bs) {
			fmt.Sscanf(bs[i], "%d", &y)
		}
		if x != y {
			if x < y {
				return -1
			}
			return 1
		}
	}
	return 0
}

// MatchesPrefix sprawdza prefiks wersji docelowej na granicy segmentu ("154" pasuje do "154.0.1", nie do "1540").
func MatchesPrefix(version, prefix string) bool {
	prefix = strings.TrimSuffix(prefix, ".")
	return prefix == "" || version == prefix || strings.HasPrefix(version, prefix+".")
}

// Query to parametry wyboru wydania dla jednego klienta.
type Query struct {
	AppID           string
	Channel         string
	Platform        string
	Arch            string
	CurrentVersion  string
	TargetPrefix    string
	RollbackAllowed bool
	// Kubełek rolloutu klienta 0–99 (stały dla instalacji, zapisany w kohorcie).
	Bucket int
}

// Select wybiera wydanie: najnowsze dostępne w kanale dla platformy, w prefiksie wersji docelowej, w zasięgu
// rolloutu. Zwraca nil, gdy klient ma już tę wersję albo nowszą — chyba że dozwolony jest rollback do prefiksu.
func (c *Catalog) Select(q Query) *Release {
	var app *App
	for i := range c.Apps {
		if strings.EqualFold(c.Apps[i].AppID, q.AppID) {
			app = &c.Apps[i]
			break
		}
	}
	if app == nil {
		return nil
	}
	var candidates []Release
	for _, release := range app.Channels[q.Channel] {
		if release.Platform == q.Platform && release.Arch == q.Arch &&
			MatchesPrefix(release.Version, q.TargetPrefix) && q.Bucket < release.Rollout {
			candidates = append(candidates, release)
		}
	}
	if len(candidates) == 0 {
		return nil
	}
	sort.Slice(candidates, func(i, j int) bool {
		return CompareVersions(candidates[i].Version, candidates[j].Version) > 0
	})
	best := candidates[0]
	cmp := CompareVersions(best.Version, q.CurrentVersion)
	if cmp > 0 || (cmp < 0 && q.RollbackAllowed && q.TargetPrefix != "") {
		return &best
	}
	return nil
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
