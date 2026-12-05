// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-update-server/internal/cup/cup.go
// Responsibility:   Implements cup.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Package cup podpisuje odpowiedzi serwera protokołem Client Update Protocol (CUP-ECDSA), zgodnie z
// //components/client_update_protocol/cup.cc Chromium: podpis ECDSA-SHA256 (DER) nad
// SHA256(request) ‖ SHA256(response) ‖ cup2key, przekazany w nagłówku X-Cup-Server-Proof jako "sig:hreq".
package cup

import (
	"crypto/ecdsa"
	"crypto/rand"
	"crypto/sha256"
	"crypto/x509"
	"encoding/hex"
	"encoding/pem"
	"errors"
	"fmt"
	"os"
	"regexp"
)

// HeaderName to nagłówek odpowiedzi z dowodem serwera (request_sender.cc).
const HeaderName = "X-Cup-Server-Proof"

var cup2keyPattern = regexp.MustCompile(`^(\d+):[\w-]{1,128}$`)

// Signer przechowuje klucz prywatny i jego wersję (klient wysyła wersję w `cup2key`).
type Signer struct {
	KeyVersion int
	key        *ecdsa.PrivateKey
}

// LoadSigner wczytuje klucz prywatny EC P-256 z pliku PEM (PKCS#8 albo SEC1).
func LoadSigner(path string, keyVersion int) (*Signer, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, fmt.Errorf("odczyt klucza CUP: %w", err)
	}
	block, _ := pem.Decode(data)
	if block == nil {
		return nil, errors.New("klucz CUP: brak bloku PEM")
	}
	var key *ecdsa.PrivateKey
	if parsed, err := x509.ParsePKCS8PrivateKey(block.Bytes); err == nil {
		ec, ok := parsed.(*ecdsa.PrivateKey)
		if !ok {
			return nil, errors.New("klucz CUP: wymagany klucz EC")
		}
		key = ec
	} else if key, err = x509.ParseECPrivateKey(block.Bytes); err != nil {
		return nil, fmt.Errorf("klucz CUP: %w", err)
	}
	if keyVersion <= 0 {
		return nil, errors.New("klucz CUP: wersja klucza musi być dodatnia")
	}
	return &Signer{KeyVersion: keyVersion, key: key}, nil
}

// NewSigner tworzy podpisującego z klucza w pamięci.
func NewSigner(key *ecdsa.PrivateKey, keyVersion int) *Signer {
	return &Signer{KeyVersion: keyVersion, key: key}
}

// ErrKeyVersion oznacza żądanie podpisu kluczem, którego serwer nie ma.
var ErrKeyVersion = errors.New("nieobsługiwana wersja klucza CUP")

// Proof zwraca wartość nagłówka X-Cup-Server-Proof dla żądania z parametrem `cup2key` (pusty `cup2key` — brak
// podpisu, zwracany jest pusty napis).
func (s *Signer) Proof(requestBody, responseBody []byte, cup2key string) (string, error) {
	if cup2key == "" {
		return "", nil
	}
	match := cup2keyPattern.FindStringSubmatch(cup2key)
	if match == nil {
		return "", errors.New("nieprawidłowy parametr cup2key")
	}
	if match[1] != fmt.Sprint(s.KeyVersion) {
		return "", ErrKeyVersion
	}
	requestHash := sha256.Sum256(requestBody)
	responseHash := sha256.Sum256(responseBody)
	inner := sha256.New()
	inner.Write(requestHash[:])
	inner.Write(responseHash[:])
	inner.Write([]byte(cup2key))
	// Klient weryfikuje ECDSA_SHA256 nad inner_hash — podpisywany jest skrót SHA-256 z inner_hash.
	digest := sha256.Sum256(inner.Sum(nil))
	signature, err := ecdsa.SignASN1(rand.Reader, s.key, digest[:])
	if err != nil {
		return "", fmt.Errorf("podpis CUP: %w", err)
	}
	return hex.EncodeToString(signature) + ":" + hex.EncodeToString(requestHash[:]), nil
}

// PublicKeyDER zwraca klucz publiczny w formacie SubjectPublicKeyInfo (DER) — do wkompilowania w klienta.
func (s *Signer) PublicKeyDER() ([]byte, error) {
	return x509.MarshalPKIXPublicKey(&s.key.PublicKey)
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
