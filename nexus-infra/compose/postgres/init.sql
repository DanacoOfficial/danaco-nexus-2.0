-- Nexus — osobna baza i rola dla każdej usługi (brak złączeń między usługami, ADR-0006).
-- Hasło ról pochodzi z POSTGRES_PASSWORD kontenera (środowisko lokalne); w produkcji role zakłada Terraform
-- z hasłami z menedżera sekretów.
\set password `echo "$POSTGRES_PASSWORD"`

CREATE ROLE nexus_account LOGIN PASSWORD :'password';
CREATE ROLE nexus_cloud LOGIN PASSWORD :'password';
CREATE ROLE nexus_assistant LOGIN PASSWORD :'password';

CREATE DATABASE nexus_account OWNER nexus_account;
CREATE DATABASE nexus_cloud OWNER nexus_cloud;
CREATE DATABASE nexus_assistant OWNER nexus_assistant;

REVOKE ALL ON DATABASE nexus_account FROM PUBLIC;
REVOKE ALL ON DATABASE nexus_cloud FROM PUBLIC;
REVOKE ALL ON DATABASE nexus_assistant FROM PUBLIC;
