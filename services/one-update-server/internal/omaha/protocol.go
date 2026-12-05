// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-update-server/internal/omaha/protocol.go
// Responsibility:   Implements protocol.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Package omaha implementuje serwer protokołu aktualizacji Omaha 4 (JSON) w wariancie klienta
// //components/update_client Chromium 154: żądanie `request.apps[]`, odpowiedź z prefiksem XSSI `)]}'`
// i potokami operacji (`pipelines`) — ADR-0007.
package omaha

// ProtocolVersion to wersja protokołu wymagana przez parser klienta (protocol_definition.h).
const ProtocolVersion = "4.0"

// XSSIPrefix poprzedza każdą odpowiedź JSON (protocol_parser_json.cc).
const XSSIPrefix = ")]}'\n"

// Request to koperta żądania klienta.
type Request struct {
	Request RequestBody `json:"request"`
}

type RequestBody struct {
	Protocol     string       `json:"protocol"`
	Updater      string       `json:"@updater"`
	UpdaterVer   string       `json:"updaterversion"`
	ProdVersion  string       `json:"prodversion"`
	AcceptFormat string       `json:"acceptformat"`
	Arch         string       `json:"arch"`
	OS           OS           `json:"os"`
	Apps         []AppRequest `json:"apps"`
}

type OS struct {
	Platform string `json:"platform"`
	Arch     string `json:"arch"`
	Version  string `json:"version"`
}

type AppRequest struct {
	AppID       string              `json:"appid"`
	Version     string              `json:"version"`
	AP          string              `json:"ap"`
	Cohort      string              `json:"cohort"`
	CohortHint  string              `json:"cohorthint"`
	Brand       string              `json:"brand"`
	UpdateCheck *UpdateCheckRequest `json:"updatecheck"`
	Ping        map[string]any      `json:"ping"`
	Events      []map[string]any    `json:"event"`
}

type UpdateCheckRequest struct {
	TargetVersionPrefix string `json:"targetversionprefix"`
	RollbackAllowed     bool   `json:"rollback_allowed"`
	UpdateDisabled      bool   `json:"updatedisabled"`
}

// Response to koperta odpowiedzi serwera.
type Response struct {
	Response ResponseBody `json:"response"`
}

type ResponseBody struct {
	Protocol string        `json:"protocol"`
	Server   string        `json:"server"`
	DayStart DayStart      `json:"daystart"`
	Apps     []AppResponse `json:"apps"`
}

type DayStart struct {
	ElapsedDays   int `json:"elapsed_days"`
	ElapsedSecond int `json:"elapsed_seconds"`
}

type AppResponse struct {
	AppID       string               `json:"appid"`
	Status      string               `json:"status"`
	Cohort      string               `json:"cohort,omitempty"`
	CohortName  string               `json:"cohortname,omitempty"`
	UpdateCheck *UpdateCheckResponse `json:"updatecheck,omitempty"`
	Ping        *PingResponse        `json:"ping,omitempty"`
}

type PingResponse struct {
	Status string `json:"status"`
}

type UpdateCheckResponse struct {
	Status      string     `json:"status"`
	NextVersion string     `json:"nextversion,omitempty"`
	Pipelines   []Pipeline `json:"pipelines,omitempty"`
}

type Pipeline struct {
	PipelineID string      `json:"pipeline_id"`
	Operations []Operation `json:"operations"`
}

type Operation struct {
	Type      string    `json:"type"`
	Size      int64     `json:"size,omitempty"`
	URLs      []URL     `json:"urls,omitempty"`
	Out       *HashSpec `json:"out,omitempty"`
	In        *HashSpec `json:"in,omitempty"`
	Previous  *HashSpec `json:"previous,omitempty"`
	Path      string    `json:"path,omitempty"`
	Arguments string    `json:"arguments,omitempty"`
}

type URL struct {
	URL string `json:"url"`
}

type HashSpec struct {
	SHA256 string `json:"sha256"`
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
