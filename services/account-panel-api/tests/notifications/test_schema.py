# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/tests/notifications/test_schema.py
# Responsibility:   Implements test_schema.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ograniczenia, uprawnienia i migracje schematu notifications."""

import uuid

import pytest

from ..db.conftest import APP_ROLE, MIGRATOR_ROLE, Database

SUB = "00000000-0000-0000-0000-000000000001"
OTHER_SUB = "00000000-0000-0000-0000-000000000002"
TABLES = {
    "notification_channel_preferences", "notification_deliveries", "notification_devices",
    "notification_email_queue", "notification_settings", "notifications",
}  # fmt: skip


def notification_tables(database: Database) -> set[str]:
    rows = database.query("SELECT tablename FROM pg_tables WHERE schemaname = 'notifications'")
    return set(rows.split())


def notification_sql(sub: str = SUB, dedupe_key: str = "mail:1", extra: str = "") -> str:
    identifier = uuid.uuid4()
    return (
        "INSERT INTO notifications.notifications "
        "(id, sub, app, kind, event_id, dedupe_key, title, url"
        f"{', ' + extra.split('=')[0] if extra else ''}) "
        f"VALUES ('{identifier}', '{sub}', 'mail', 'mail.message', '{identifier}', "
        f"'{dedupe_key}', 'Nowa wiadomość', '/mail'{', ' + extra.split('=')[1] if extra else ''})"
    )


def device_sql(endpoint_hash: str, sub: str = SUB, extra: str = "") -> str:
    return (
        "INSERT INTO notifications.notification_devices "
        "(id, sub, channel, endpoint_hash, endpoint_enc, client_id"
        f"{', ' + extra.split('=')[0] if extra else ''}) "
        f"VALUES ('{uuid.uuid4()}', '{sub}', 'webpush', '{endpoint_hash}', '\\x00', 'nexus-home-web'"
        f"{', ' + extra.split('=')[1] if extra else ''})"
    )


def settings_sql(column: str, value: str) -> str:
    return f"INSERT INTO notifications.notification_settings (sub, {column}) VALUES ('{SUB}', '{value}')"


def channel_preference_sql(channel: str) -> str:
    columns = "(sub, app, kind, channel, enabled)"
    return (
        f"INSERT INTO notifications.notification_channel_preferences {columns} "
        f"VALUES ('{SUB}', 'mail', '*', '{channel}', true)"
    )


def test_upgrade_creates_notification_tables(migrated: Database) -> None:
    assert notification_tables(migrated) == TABLES


def test_downgrade_one_revision_and_upgrade_again(migrated: Database) -> None:
    migrated.alembic("downgrade", "-1")
    assert notification_tables(migrated) == set()
    assert (
        migrated.query("SELECT count(*) FROM pg_tables WHERE tablename = 'account_profile'") == "1"
    )
    migrated.alembic("upgrade", "head")
    assert notification_tables(migrated) == TABLES


def test_app_role_has_dml_but_no_ddl_in_notifications_schema(migrated: Database) -> None:
    migrated.query(notification_sql(), APP_ROLE)
    migrated.query("UPDATE notifications.notifications SET count = 2", APP_ROLE)
    assert migrated.query("SELECT count FROM notifications.notifications", APP_ROLE) == "2"
    assert "permission denied" in migrated.failure(
        "CREATE TABLE notifications.intruder (id int)", APP_ROLE
    )
    assert "must be owner" in migrated.failure("DROP TABLE notifications.notifications", APP_ROLE)


def test_migrator_owns_notifications_schema(migrated: Database) -> None:
    owner = migrated.query(
        "SELECT nspowner::regrole FROM pg_namespace WHERE nspname = 'notifications'"
    )
    assert owner == MIGRATOR_ROLE


def test_dedupe_key_is_unique_per_account(migrated: Database) -> None:
    migrated.query(notification_sql(), APP_ROLE)
    error = migrated.failure(notification_sql(), APP_ROLE)
    assert "uq_notifications_sub_dedupe_key" in error
    migrated.query(notification_sql(sub=OTHER_SUB), APP_ROLE)
    migrated.query(notification_sql(dedupe_key="mail:2"), APP_ROLE)


def test_endpoint_hash_is_unique_across_accounts(migrated: Database) -> None:
    migrated.query(device_sql("a" * 64), APP_ROLE)
    error = migrated.failure(device_sql("a" * 64, sub=OTHER_SUB), APP_ROLE)
    assert "uq_notification_devices_endpoint_hash" in error


@pytest.mark.parametrize(
    ("statement", "constraint"),
    [
        (notification_sql(extra="priority='critical'"), "ck_notifications_priority"),
        (notification_sql(extra="count=0"), "ck_notifications_count"),
        (
            device_sql("b" * 64, extra="apns_environment='beta'"),
            "ck_notification_devices_apns_environment",
        ),
        (settings_sql("preview_mode", "all"), "ck_notification_settings_preview_mode"),
        (settings_sql("email_digest", "weekly"), "ck_notification_settings_email_digest"),
        (
            channel_preference_sql("sms"),
            "ck_notification_channel_preferences_channel",
        ),
    ],
)
def test_enumerated_columns_reject_unknown_values(
    migrated: Database, statement: str, constraint: str
) -> None:
    assert constraint in migrated.failure(statement, APP_ROLE)


def test_device_channel_and_delivery_enumerations(migrated: Database) -> None:
    assert "ck_notification_devices_channel" in migrated.failure(
        device_sql("c" * 64).replace("'webpush'", "'sms'"), APP_ROLE
    )
    migrated.query(notification_sql(), APP_ROLE)
    template = (
        "INSERT INTO notifications.notification_deliveries "
        "(id, notification_id, channel, kind_of_delivery, state) "
        "SELECT gen_random_uuid(), id, '{channel}', '{kind}', '{state}' "
        "FROM notifications.notifications"
    )
    for field, bad in (("channel", "sms"), ("kind", "hide"), ("state", "lost")):
        values = {"channel": "email", "kind": "show", "state": "queued", field: bad}
        constraint = {"channel": "channel", "kind": "kind_of_delivery", "state": "state"}[field]
        error = migrated.failure(template.format(**values), APP_ROLE)
        assert f"ck_notification_deliveries_{constraint}" in error


def test_defaults_match_architecture(migrated: Database) -> None:
    migrated.query(
        f"INSERT INTO notifications.notification_settings (sub) VALUES ('{SUB}')", APP_ROLE
    )
    row = migrated.query(
        "SELECT preview_mode, email_digest, paused_until IS NULL, version "
        "FROM notifications.notification_settings"
    )
    assert row == "sender|off|t|1"
    migrated.query(device_sql("d" * 64), APP_ROLE)
    assert (
        migrated.query(
            "SELECT failures, disabled_at IS NULL FROM notifications.notification_devices"
        )
        == "0|t"
    )


def test_deliveries_require_existing_notification(migrated: Database) -> None:
    error = migrated.failure(
        "INSERT INTO notifications.notification_deliveries (id, notification_id, channel) "
        f"VALUES ('{uuid.uuid4()}', '{uuid.uuid4()}', 'inapp')",
        APP_ROLE,
    )
    assert "fk_notification_deliveries_notification_id_notifications" in error


@pytest.mark.parametrize(
    "index",
    [
        "ix_notifications_sub_created_at",
        "ix_notifications_sub_unread",
        "ix_notifications_sub_group_key_unread",
        "ix_notification_devices_sub_active",
        "ix_notification_deliveries_state_next_attempt_at",
        "ix_notification_deliveries_notification_id",
    ],
)
def test_architecture_indexes_exist(migrated: Database, index: str) -> None:
    assert migrated.query(f"SELECT count(*) FROM pg_indexes WHERE indexname = '{index}'") == "1"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
