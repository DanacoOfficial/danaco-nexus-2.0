# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/contract/test_event_schemas.py
# Responsibility:   Implements test_event_schemas.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import copy
import json

import pytest
from contracts_helpers import (
    ZDARZENIA,
    nazwy_wlasciwosci,
    rejestr_schematow,
    schematy_zdarzen,
    wczytaj,
    wyjatek_dotyczy,
)
from jsonschema import Draft202012Validator

KATALOG_A6 = {
    "identity": [
        "account.created",
        "account.updated",
        "account.email_changed",
        "account.email_verified",
        "account.disabled",
        "account.enabled",
        "credentials.changed",
        "session.created",
        "session.revoked",
        "device.registered",
        "device.revoked",
        "account.deleted",
        "account.purged",
        "account.export_requested",
        "account.export_ready",
        "organization.membership_changed",
        "organization.sso_changed",
        "signing_key.rotated",
    ],
    "billing": [
        "subscription.changed",
        "entitlements.changed",
        "usage.threshold_reached",
        "usage.changed",
        "credits.low",
        "credits.exhausted",
        "credits.topped_up",
        "invoice.issued",
        "invoice.paid",
        "credit_note.issued",
        "payment.failed",
        "renewal.upcoming",
    ],
    "platform": [
        "release.accepted",
        "release.rejected",
        "release.staged",
        "release.promoted",
        "ecosystem.staged",
        "ecosystem.promoted",
        "ecosystem.rolled_back",
        "component.rolled_back",
        "doctor.failed",
        "doctor.recovered",
        "operator_role.changed",
        "migration_step.completed",
        "support_ticket.created",
        "support_ticket.answered",
        "support_ticket.sla_breached",
        "incident.opened",
        "incident.updated",
        "incident.resolved",
        "maintenance.scheduled",
        "alert.fired",
        "help_export.published",
    ],
    "home": [
        "preferences.changed",
        "settings.changed",
        "profile.changed",
        "onboarding.completed",
        "premium_offer.viewed",
        "premium_extension.viewed",
        "premium_extension.activated",
    ],
}
TYPY = sorted(f"{wydawca}.{nazwa}" for wydawca, nazwy in KATALOG_A6.items() for nazwa in nazwy)


def walidator(schemat, rejestr):
    return Draft202012Validator(schemat, registry=rejestr)


def test_plik_na_kazdy_typ_z_katalogu_a6():
    fundament = {typ for typ in schematy_zdarzen() if typ.split(".")[0] in KATALOG_A6}
    assert sorted(fundament) == TYPY


def test_schematy_sa_poprawne_wg_metaschematu():
    for schemat in schematy_zdarzen().values():
        Draft202012Validator.check_schema(schemat)


@pytest.mark.parametrize("typ", TYPY)
def test_przyklad_przechodzi_walidacje(typ):
    schemat = schematy_zdarzen()[typ]
    assert schemat["$id"].endswith(f"/{typ}.v1.json")
    assert len(schemat["examples"]) >= 1
    for przyklad in schemat["examples"]:
        assert przyklad["type"] == typ and przyklad["data_version"] == 1
        walidator(schemat, rejestr_schematow()).validate(przyklad)


@pytest.mark.parametrize("typ", TYPY)
def test_inny_typ_wersja_i_pole_dodatkowe_sa_odrzucane(typ):
    schemat = schematy_zdarzen()[typ]
    w = walidator(schemat, rejestr_schematow())
    bazowy = schemat["examples"][0]
    for zmiana in (
        {
            "type": "identity.account.created"
            if typ != "identity.account.created"
            else "home.profile.changed"
        },
        {"data_version": 2},
        {"event_id": bazowy["id"]},
    ):
        assert not w.is_valid({**bazowy, **zmiana})
    z_polem = copy.deepcopy(bazowy)
    z_polem["data"]["pole_spoza_kontraktu"] = 1
    assert not w.is_valid(z_polem)


def test_zdarzenia_platform_poza_zgloszeniami_maja_subject_null():
    for typ, schemat in schematy_zdarzen().items():
        if (
            typ.startswith("platform.")
            and not typ.startswith("platform.support_ticket.created")
            and not typ.startswith("platform.support_ticket.answered")
        ):
            w = walidator(schemat, rejestr_schematow())
            przyklad = copy.deepcopy(schemat["examples"][0])
            assert przyklad["subject"] is None
            przyklad["subject"] = "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b"
            assert not w.is_valid(przyklad), typ


def test_zaden_schemat_nie_zawiera_pola_zakazanego():
    zakazane = wczytaj(ZDARZENIA / "forbidden-fields.json")
    for typ, schemat in schematy_zdarzen().items():
        dozwolone = {w["field"] for w in zakazane["exceptions"] if wyjatek_dotyczy(w, typ)}
        nazwy = set(nazwy_wlasciwosci(schemat["properties"]["data"]))
        assert not (nazwy & set(zakazane["fields"])) - dozwolone, typ


def test_wyjatki_pol_zakazanych_wskazuja_istniejace_typy_i_pola():
    zakazane = wczytaj(ZDARZENIA / "forbidden-fields.json")
    for wyjatek in zakazane["exceptions"]:
        assert wyjatek["field"] in zakazane["fields"]
        trafione = [t for t in schematy_zdarzen() if wyjatek_dotyczy(wyjatek, t)]
        assert trafione, wyjatek


def test_przyklady_nie_zawieraja_sekretow():
    for plik in ZDARZENIA.glob("*.v1.json"):
        tekst = plik.read_text(encoding="utf-8")
        assert "BEGIN" not in tekst and "Bearer" not in tekst, plik.name
        json.loads(tekst)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
