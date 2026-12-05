// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-update-server/internal/omaha/handler.go
// Responsibility:   Implements handler.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
package omaha

import (
	"crypto/rand"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"math/big"
	"net/http"
	"regexp"
	"strconv"
	"strings"
	"sync/atomic"
	"time"

	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/catalog"
	"github.com/DanacoOfficial/danaco-nexus-2.0/services/one-update-server/internal/cup"
)

// MaxRequestBytes ogranicza rozmiar żądania (klient wysyła kilka KiB).
const MaxRequestBytes = 256 * 1024

// Epoka licznika dni Omaha: 2007-01-01 (daystart.elapsed_days).
var omahaEpoch = time.Date(2007, 1, 1, 0, 0, 0, 0, time.UTC)

var cohortPattern = regexp.MustCompile(`^nx1:(\d{1,2})$`)

// Metrics to liczniki eksportowane w formacie Prometheus.
type Metrics struct {
	Requests   atomic.Int64
	Updates    atomic.Int64
	NoUpdates  atomic.Int64
	BadRequest atomic.Int64
}

// Handler obsługuje POST /service/update2/json.
type Handler struct {
	Catalog func() *catalog.Catalog
	Signer  *cup.Signer
	Logger  *slog.Logger
	Metrics *Metrics
	Now     func() time.Time
}

// Funkcja bucketFromCohort odczytuje kubełek rolloutu z kohorty nadanej wcześniej przez serwer albo losuje nowy.
func bucketFromCohort(cohort string) (int, string) {
	if match := cohortPattern.FindStringSubmatch(cohort); match != nil {
		bucket, _ := strconv.Atoi(match[1])
		return bucket, cohort
	}
	n, err := rand.Int(rand.Reader, big.NewInt(100))
	if err != nil {
		n = big.NewInt(0)
	}
	bucket := int(n.Int64())
	return bucket, fmt.Sprintf("nx1:%d", bucket)
}

func (h *Handler) fail(w http.ResponseWriter, status int, message string) {
	h.Metrics.BadRequest.Add(1)
	http.Error(w, message, status)
}

func (h *Handler) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		w.Header().Set("Allow", http.MethodPost)
		h.fail(w, http.StatusMethodNotAllowed, "wymagane POST")
		return
	}
	h.Metrics.Requests.Add(1)
	body, err := io.ReadAll(http.MaxBytesReader(w, r.Body, MaxRequestBytes))
	if err != nil {
		h.fail(w, http.StatusRequestEntityTooLarge, "żądanie za duże")
		return
	}
	var request Request
	if err := json.Unmarshal(body, &request); err != nil || request.Request.Protocol != ProtocolVersion {
		h.fail(w, http.StatusBadRequest, "wymagany protokół Omaha 4.0 (JSON)")
		return
	}
	current := h.Catalog()
	now := h.Now().UTC()
	response := Response{Response: ResponseBody{
		Protocol: ProtocolVersion,
		Server:   "nexus",
		DayStart: DayStart{
			ElapsedDays:   int(now.Sub(omahaEpoch).Hours() / 24),
			ElapsedSecond: now.Hour()*3600 + now.Minute()*60 + now.Second(),
		},
		Apps: []AppResponse{},
	}}
	platform := request.Request.OS.Platform
	arch := request.Request.Arch
	if arch == "" {
		arch = request.Request.OS.Arch
	}
	for _, app := range request.Request.Apps {
		result := AppResponse{AppID: app.AppID, Status: "ok"}
		if app.Ping != nil || len(app.Events) > 0 {
			result.Ping = &PingResponse{Status: "ok"}
		}
		if app.UpdateCheck != nil {
			bucket, cohort := bucketFromCohort(app.Cohort)
			channel := catalog.ChannelFromAP(app.AP)
			result.Cohort = cohort
			result.CohortName = channel
			result.UpdateCheck = h.updateCheck(current, app, channel, platform, arch, bucket)
		}
		response.Response.Apps = append(response.Response.Apps, result)
	}
	payload, err := json.Marshal(response)
	if err != nil {
		h.fail(w, http.StatusInternalServerError, "błąd serializacji")
		return
	}
	responseBody := append([]byte(XSSIPrefix), payload...)
	proof, err := h.Signer.Proof(body, responseBody, r.URL.Query().Get("cup2key"))
	if err != nil {
		status := http.StatusBadRequest
		if errors.Is(err, cup.ErrKeyVersion) {
			// Klient z nieznaną wersją klucza nie może zweryfikować odpowiedzi — odrzucenie zamiast odpowiedzi bez dowodu.
			status = http.StatusForbidden
		}
		h.fail(w, status, err.Error())
		return
	}
	if proof != "" {
		w.Header().Set(cup.HeaderName, proof)
	}
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	_, _ = w.Write(responseBody)
}

func (h *Handler) updateCheck(current *catalog.Catalog, app AppRequest, channel, platform, arch string, bucket int) *UpdateCheckResponse {
	if app.UpdateCheck.UpdateDisabled {
		h.Metrics.NoUpdates.Add(1)
		return &UpdateCheckResponse{Status: "noupdate"}
	}
	release := current.Select(catalog.Query{
		AppID:           app.AppID,
		Channel:         channel,
		Platform:        platform,
		Arch:            arch,
		CurrentVersion:  app.Version,
		TargetPrefix:    app.UpdateCheck.TargetVersionPrefix,
		RollbackAllowed: app.UpdateCheck.RollbackAllowed,
		Bucket:          bucket,
	})
	if release == nil {
		h.Metrics.NoUpdates.Add(1)
		return &UpdateCheckResponse{Status: "noupdate"}
	}
	h.Metrics.Updates.Add(1)
	h.Logger.Info("aktualizacja", "app", app.AppID, "from", app.Version, "to", release.Version, "channel", channel)
	run := Operation{Type: "run", Path: release.RunPath, Arguments: release.RunArguments}
	var pipelines []Pipeline
	// Najpierw wybiera łatkę różnicową dla bieżącej wersji klienta, potem pakiet pełny jako rezerwę.
	for _, diff := range release.Diffs {
		if diff.FromVersion != app.Version {
			continue
		}
		pipelines = append(pipelines, Pipeline{
			PipelineID: "diff_" + diff.Format,
			Operations: []Operation{
				{Type: "download", Size: diff.Size, URLs: []URL{{URL: diff.URL}}, Out: &HashSpec{SHA256: diff.SHA256}},
				{Type: diff.Format, Previous: &HashSpec{SHA256: diff.FromSHA256}, Out: &HashSpec{SHA256: diff.ResultSHA256}},
				{Type: "crx3", In: &HashSpec{SHA256: diff.ResultSHA256}},
				run,
			},
		})
	}
	pipelines = append(pipelines, Pipeline{
		PipelineID: "full",
		Operations: []Operation{
			{Type: "download", Size: release.Full.Size, URLs: []URL{{URL: release.Full.URL}}, Out: &HashSpec{SHA256: release.Full.SHA256}},
			{Type: "crx3", In: &HashSpec{SHA256: release.Full.SHA256}},
			run,
		},
	})
	return &UpdateCheckResponse{Status: "ok", NextVersion: release.Version, Pipelines: pipelines}
}

// WriteMetrics zapisuje liczniki w formacie tekstowym Prometheus.
func (m *Metrics) WriteMetrics(w io.Writer) {
	lines := []string{
		"# TYPE nexus_update_requests_total counter",
		fmt.Sprintf("nexus_update_requests_total %d", m.Requests.Load()),
		"# TYPE nexus_update_offers_total counter",
		fmt.Sprintf("nexus_update_offers_total %d", m.Updates.Load()),
		"# TYPE nexus_update_noupdate_total counter",
		fmt.Sprintf("nexus_update_noupdate_total %d", m.NoUpdates.Load()),
		"# TYPE nexus_update_bad_requests_total counter",
		fmt.Sprintf("nexus_update_bad_requests_total %d", m.BadRequest.Load()),
	}
	_, _ = io.WriteString(w, strings.Join(lines, "\n")+"\n")
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
