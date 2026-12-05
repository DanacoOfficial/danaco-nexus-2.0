// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-update-server/cmd/update-server/catalog_cmd.go
// Responsibility:   Implements catalog_cmd.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
package main

import (
	"errors"
	"flag"
	"fmt"
	"io"

	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/catalog"
)

const catalogUsage = `update-server catalog publish  --catalog <plik> --app <appId> --channel <kanał> --version <wersja>
                               --platform <linux|win|mac> --arch <x64|arm64> --url <adres pakietu>
                               (--file <pakiet> | --size <bajty> --sha256 <skrót>) --run-path <instalator>
                               [--run-args <argumenty>] [--rollout <0–100, domyślnie 100>]
update-server catalog rollout  --catalog <plik> --app <appId> --channel <kanał> --version <wersja>
                               --platform <platforma> --arch <architektura> --rollout <0–100>`

// Funkcja catalogCommand obsługuje publikację wydań z potoku CI (runbook, sekcja „Wydania przeglądarki”): zmienia katalog
// i zapisuje go atomowo. Zapisany plik trafia do ConfigMap `nexus-update-catalog`.
func catalogCommand(args []string, out io.Writer) error {
	if len(args) == 0 {
		return errors.New(catalogUsage)
	}
	flags := flag.NewFlagSet("catalog "+args[0], flag.ContinueOnError)
	flags.SetOutput(out)
	path := flags.String("catalog", "", "plik katalogu JSON")
	appID := flags.String("app", "", "identyfikator aplikacji (GUID)")
	channel := flags.String("channel", "", "kanał: stable, beta, dev")
	version := flags.String("version", "", "wersja wydania")
	platform := flags.String("platform", "", "platforma")
	arch := flags.String("arch", "", "architektura")
	rollout := flags.Int("rollout", 100, "odsetek rolloutu 0–100")
	url := flags.String("url", "", "adres pakietu pełnego")
	file := flags.String("file", "", "pakiet na dysku (rozmiar i SHA-256 liczone z pliku)")
	size := flags.Int64("size", 0, "rozmiar pakietu w bajtach")
	sha := flags.String("sha256", "", "SHA-256 pakietu")
	runPath := flags.String("run-path", "", "polecenie instalatora w pakiecie CRX3")
	runArgs := flags.String("run-args", "", "argumenty instalatora")
	if err := flags.Parse(args[1:]); err != nil {
		return err
	}
	if *path == "" || *appID == "" || *channel == "" || *version == "" || *platform == "" || *arch == "" {
		return errors.New(catalogUsage)
	}

	current, err := catalog.LoadOrEmpty(*path)
	if err != nil {
		return err
	}
	switch args[0] {
	case "publish":
		if *file != "" {
			if *size, *sha, err = catalog.DescribeFile(*file); err != nil {
				return fmt.Errorf("pakiet: %w", err)
			}
		}
		release := catalog.Release{
			Version:      *version,
			Platform:     *platform,
			Arch:         *arch,
			Rollout:      *rollout,
			Full:         catalog.Package{URL: *url, Size: *size, SHA256: *sha},
			RunPath:      *runPath,
			RunArguments: *runArgs,
		}
		if err := current.Publish(*appID, *channel, release); err != nil {
			return err
		}
	case "rollout":
		if err := current.SetRollout(*appID, *channel, *version, *platform, *arch, *rollout); err != nil {
			return err
		}
	default:
		return errors.New(catalogUsage)
	}
	if err := current.Save(*path); err != nil {
		return err
	}
	fmt.Fprintf(out, "katalog %s: %s %s %s/%s w kanale %s, rollout %d%%\n",
		*path, args[0], *version, *platform, *arch, *channel, *rollout)
	return nil
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
