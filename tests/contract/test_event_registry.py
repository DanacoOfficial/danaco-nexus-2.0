# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/contract/test_event_registry.py
# Responsibility:   Implements test_event_registry.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import copy
import re

import pytest
from contracts_helpers import (
    KONTRAKTY,
    ZDARZENIA,
    nazwy_wlasciwosci,
    rejestr_schematow,
    schematy_zdarzen,
    wczytaj,
    wyjatek_dotyczy,
)
from jsonschema import Draft202012Validator

REJESTR = wczytaj(ZDARZENIA / "registry.json")
WPISY = {wpis["type"]: wpis for wpis in REJESTR["types"]}
TYPY = sorted(WPISY)

OCZEKIWANE_TYPY_APLIKACJI = {
    "mail": "mailbox.created mailbox.suspended mailbox.resumed mailbox.deletion_scheduled mailbox.deleted "
    "message.received message.updated message.deleted message.quarantined delivery.failed "
    "sending.throttled quota.exceeded",
    "one": "device.registered device.removed sync.reset sync.keys_changed history.changed",
    "cloud": "account.provisioned file.created file.updated file.moved file.deleted file.restored "
    "file.purged folder.created file.quarantined share.created share.deleted",
    "photos": "photo.created photo.updated photo.deleted album.created album.updated album.deleted "
    "share.created share.deleted upload.completed",
    "calendar": "event.created event.updated event.deleted event.reminder_due task.created task.updated "
    "task.completed task.deleted task.due note.created note.updated note.deleted calendar.shared "
    "calendar.unshared invitation.received invitation.replied import.completed",
    "contacts": "contact.created contact.updated contact.deleted contact.merged group.created "
    "group.updated group.deleted import.completed duplicates.detected",
    "password": "vault.passphrase_set vault.passphrase_changed recovery.envelope_created "
    "recovery.envelope_used recovery.envelope_invalidated import.completed export.completed "
    "checkup.completed",
    "wallet": "pass.event_upcoming pass.expiring pass.created pass.updated pass.deleted",
    "chat": "conversation.created member.added member.removed conversation.read message.created "
    "message.edited message.deleted request.created report.created",
    "search": "document.indexed document.deleted source.disabled web.limit_reached",
}
TYPY_WARUNKOWE = {
    "billing.usage.changed",
    "one.history.changed",
    "wallet.pass.created",
    "wallet.pass.updated",
    "wallet.pass.deleted",
}

TYPY_WYCOFANE = [
    r"billing\.(entitlement\.changed|plan\.changed|premium\.(started|ended)|subscription\.(expired|activated))",
    r"billing\.(group\..*|seat\.(assigned|released)|trial\.ending)",
    r"(platnosci|tozsamosc)\..*",
    r"identity\.account\.(locked|deletion_requested|deletion_completed)",
    r"identity\.user\.deleted",
    r"home\.(profile|settings)\.updated",
    r"home\.(account|export)\..*",
    r"agent\.job\..*",
    r"[a-z0-9-]+\.account_data\.deleted",
    r"(?!identity\.)[a-z0-9-]+\.account\.purged",
    r"[a-z0-9-]+\.export\.part_(ready|failed)",
    r"mail\.message\.(read|sent)",
    r"cloud\.(folder\.deleted|storage_usage\.changed|storage_quota\.state_changed|share\.revoked)",
    r"photos\.(share\.revoked|album\.shared)",
    r"calendar\.task\.due_soon",
    r"wallet\.pass\..*_reminder_due",
    r"wallet\.billing_portal\.opened",
    r"chat\.(message\.sent|conversation\.member_.*|attachment\..*)",
    r"one\.(sync\.cleared|sync_data\.changed|release\.published)",
    r"password\.breach\.detected",
    r"search\.reindex\..*",
    r"[a-z0-9-]+\.premium_extension\.(clicked|dismissed)",
    r"platform\.migration\.account_completed",
    r"agent-nexus\.run\.finished",
]
GRUPY_WYCOFANE = {"calendar.provisioning", "contacts.provisioning"}


def walidator(schemat):
    return Draft202012Validator(schemat, registry=rejestr_schematow())


def test_rejestr_przechodzi_schemat_rejestru():
    schemat = wczytaj(ZDARZENIA / "registry.schema.json")
    bledy = [e.message for e in Draft202012Validator(schemat).iter_errors(REJESTR)]
    assert bledy == []


def test_typy_w_rejestrze_sa_unikalne():
    assert len(TYPY) == len(REJESTR["types"])


def test_kazdy_typ_ma_schemat_data_i_kazdy_schemat_ma_wpis():
    schematy = schematy_zdarzen()
    for typ, wpis in WPISY.items():
        assert wpis["data_schema"] == f"{typ}.v{wpis['data_version']}.json"
        assert (ZDARZENIA / wpis["data_schema"]).is_file(), typ
    assert sorted(schematy) == TYPY


def test_wlasciciel_jest_prefiksem_typu():
    for typ, wpis in WPISY.items():
        assert wpis["owner"] == typ.split(".")[0], typ


def test_kazdy_typ_ma_konsumenta_z_listy_grup():
    grupy = REJESTR["groups"]
    for typ, wpis in WPISY.items():
        assert wpis["consumers"], typ
        assert set(wpis["consumers"]) <= set(grupy), (typ, set(wpis["consumers"]) - set(grupy))


def test_grupy_wskazuja_skladniki_z_rejestru_uslug():
    skladniki = {
        s["id_kodu"]
        for s in wczytaj(
            KONTRAKTY.parents[1] / "services" / "platform-server" / "src" / "platform_server" / "components.json"
        )
    }
    assert set(REJESTR["groups"].values()) <= skladniki


def test_grupy_wycofane_nie_wystepuja():
    uzyte = set(REJESTR["groups"]) | {g for w in WPISY.values() for g in w["consumers"]}
    assert not uzyte & GRUPY_WYCOFANE


@pytest.mark.parametrize("wzorzec", TYPY_WYCOFANE)
def test_rejestr_nie_zawiera_typow_wycofanych(wzorzec):
    assert [t for t in TYPY if re.fullmatch(wzorzec, t)] == []


def test_rejestr_zawiera_dokladnie_typy_aplikacji_i_lejka():
    oczekiwane = {
        f"{wlasciciel}.{nazwa}"
        for wlasciciel, nazwy in OCZEKIWANE_TYPY_APLIKACJI.items()
        for nazwa in nazwy.split()
    }
    for aplikacja in OCZEKIWANE_TYPY_APLIKACJI:
        oczekiwane |= {
            f"{aplikacja}.premium_extension.viewed",
            f"{aplikacja}.premium_extension.activated",
        }
    assert {t for t in TYPY if t.split(".")[0] in OCZEKIWANE_TYPY_APLIKACJI} == oczekiwane
    assert {"home.premium_extension.viewed", "home.premium_extension.activated"} <= set(TYPY)


def test_typy_warunkowe_maja_status_proposed_a_pozostale_aplikacji_active():
    for typ, wpis in WPISY.items():
        assert (wpis["status"] == "proposed") == (typ in TYPY_WARUNKOWE), typ


def test_wpisy_fundamentu_pokrywaja_katalog_a6():
    fundament = {t for t in TYPY if t.split(".")[0] in {"identity", "billing", "platform", "home"}}
    assert len(fundament) == 58


@pytest.mark.parametrize("typ", TYPY)
def test_schemat_zgadza_sie_z_wpisem(typ):
    wpis, schemat = WPISY[typ], schematy_zdarzen()[typ]
    Draft202012Validator.check_schema(schemat)
    wlasciwosci = schemat["properties"]
    assert wlasciwosci["type"] == {"const": typ}
    assert wlasciwosci["data_version"] == {"const": wpis["data_version"]}
    dane = wlasciwosci["data"]
    wymagane_object_id = "object_id" in dane.get("required", [])
    assert wymagane_object_id == wpis["object_id_required"]
    if not wpis["object_id_required"]:
        assert "object_id" not in dane.get("properties", {})
    w = walidator(schemat)
    for przyklad in schemat["examples"]:
        assert przyklad["source"] in wpis["source"]
        w.validate(przyklad)
    for zrodlo in wpis["source"]:
        assert w.is_valid({**schemat["examples"][0], "source": zrodlo})
    assert not w.is_valid({**schemat["examples"][0], "source": "nexus-obcy/api"})


@pytest.mark.parametrize("typ", TYPY)
def test_schemat_odrzuca_inny_typ_wersje_i_pole_dodatkowe(typ):
    schemat = schematy_zdarzen()[typ]
    w = walidator(schemat)
    bazowy = schemat["examples"][0]
    inny = (
        "identity.account.created" if typ != "identity.account.created" else "home.profile.changed"
    )
    assert not w.is_valid({**bazowy, "type": inny})
    assert not w.is_valid({**bazowy, "data_version": bazowy["data_version"] + 1})
    z_polem = copy.deepcopy(bazowy)
    z_polem["data"]["pole_spoza_kontraktu"] = 1
    assert not w.is_valid(z_polem)
    if schemat["properties"]["data"].get("required"):
        pole = schemat["properties"]["data"]["required"][0]
        bez_pola = copy.deepcopy(bazowy)
        del bez_pola["data"][pole]
        assert not w.is_valid(bez_pola)


def test_zaden_schemat_rejestru_nie_zawiera_pola_zakazanego():
    zakazane = wczytaj(ZDARZENIA / "forbidden-fields.json")
    for typ in TYPY:
        dozwolone = {w["field"] for w in zakazane["exceptions"] if wyjatek_dotyczy(w, typ)}
        nazwy = set(nazwy_wlasciwosci(schematy_zdarzen()[typ]["properties"]["data"]))
        assert not (nazwy & set(zakazane["fields"])) - dozwolone, typ


def test_pliki_kontraktow_nie_zawieraja_nazw_wycofanych_ani_skladni_outboxu():
    zakazane = [
        wiersz
        for wiersz in (KONTRAKTY / "retired-names.txt").read_text(encoding="utf-8").splitlines()
        if wiersz
    ]
    for plik in ZDARZENIA.glob("*.json"):
        tekst = plik.read_text(encoding="utf-8")
        assert not re.search(r"mail\.message\.read|event_outbox|home\.export\.requested", tekst), (
            plik.name
        )
        for wzorzec in zakazane:
            assert not re.search(wzorzec, tekst), (plik.name, wzorzec)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
