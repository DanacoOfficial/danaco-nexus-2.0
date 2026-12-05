#!/usr/bin/env bash
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           deploy/save-token.sh
# Responsibility:   Implements save-token.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

# Zapisuje token OAuth Claude Code CLI w profilu modułu agent.
#
# Token tworzy właściciel konta poleceniem:  claude setup-token
# Następnie:  sudo -u <konto usługi> env DANACO_NEXUS_2_CLAUDE_PROFILE_DIR=<profil> deploy/save-token.sh [--account NAZWA]
# Z --account token trafia do <profil>/oauth-tokens/NAZWA (np. account-1): agent pracuje na kolejnych
# kontach z tego katalogu i przechodzi na następne po limicie (engine/accounts.py).
# Bez --account token trafia do <profil>/oauth-token, używanego tylko wtedy, gdy katalogu kont nie ma.
# Token można wkleić w całości, także zawinięty w kilka linii (tak wyświetla go setup-token);
# wklejanie kończy pusta linia. Znaki nie są wyświetlane. Zapisywany jest wyłącznie poprawny token
# (prefiks OAuth Claude Code) z prawami 600.
# Zmienne: DANACO_NEXUS_2_SERVICE_USER — konto usługi (domyślnie nexus-agent), DANACO_NEXUS_2_CLAUDE_PROFILE_DIR —
# profil CLI czytany przez aplikację (wymagany). sudo czyści środowisko, więc zmienne podaje się przez env.
set -euo pipefail

SERVICE_USER="${DANACO_NEXUS_2_SERVICE_USER:-nexus-agent}"
PROFILE="${DANACO_NEXUS_2_CLAUDE_PROFILE_DIR:-}"
PREFIX='sk''-ant-oat01-'
PATTERN="^${PREFIX}[A-Za-z0-9_-]{60,}$"
ACCOUNT=""
while [ $# -gt 0 ]; do
    case "$1" in
        --account) ACCOUNT="${2:-}"; shift 2 || { echo "Po --account podaj nazwę konta." >&2; exit 1; } ;;
        --account=*) ACCOUNT="${1#--account=}"; shift ;;
        *) echo "Nieznany parametr: $1 (dozwolony: --account NAZWA)" >&2; exit 1 ;;
    esac
done
if [ -z "$PROFILE" ]; then
    echo "Ustaw DANACO_NEXUS_2_CLAUDE_PROFILE_DIR na profil CLI czytany przez aplikację." >&2
    exit 1
fi
if [ -n "$ACCOUNT" ] && ! [[ "$ACCOUNT" =~ ^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$ ]]; then
    echo "Nazwa konta: litery, cyfry, - i _ (np. account-1)." >&2
    exit 1
fi
if [ -n "$ACCOUNT" ]; then
    TARGET="$PROFILE/oauth-tokens/$ACCOUNT"
else
    TARGET="$PROFILE/oauth-token"
fi

if [ "$(id -un)" != "$SERVICE_USER" ]; then
    echo "Uruchom jako $SERVICE_USER: sudo -u $SERVICE_USER $0" >&2
    exit 1
fi

echo "Wklej token OAuth (wynik claude setup-token), a potem naciśnij Enter jeszcze raz:"
pasted=""
while IFS= read -r -s line; do
    [ -z "${line//[[:space:]]/}" ] && [ -n "$pasted" ] && break
    pasted+="$line"
done
echo
# Usunięcie odstępów z zawijania linii i znaczników wklejania terminala.
token="$(printf '%s' "$pasted" | tr -d '[:space:]' | sed -e 's/\x1b\[20[01]~//g')"
if ! [[ "$token" =~ $PATTERN ]]; then
    echo "To nie jest token Claude Code (oczekiwano prefiksu OAuth, otrzymano ${#token} znaków). Nic nie zapisano." >&2
    exit 1
fi
umask 077
mkdir -p "$(dirname "$TARGET")"
# Plik tymczasowy zaczyna się kropką: wybór kont (engine/accounts.py) pomija takie nazwy.
TEMPORARY="$(dirname "$TARGET")/.$(basename "$TARGET").new"
printf '%s\n' "$token" > "$TEMPORARY"
mv -f "$TEMPORARY" "$TARGET"
echo "Zapisano token (${#token} znaków) w $TARGET."

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
