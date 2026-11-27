-- KU-VC Phase 2: issuer-side source-of-truth tables for PostgresDataProviderPlugin
-- SYNTHETIC DATA ONLY. Apache 2.0 License.
-- Idempotent: safe to run on a fresh initdb (mounted as 04-ku_tables.sql) and
-- re-run against a live database via infra/seed_ku_tables.sh.

\c inji_certify postgres

CREATE TABLE IF NOT EXISTS certify.ku_students (
    student_id      VARCHAR(32)  PRIMARY KEY,
    full_name       VARCHAR(128) NOT NULL,
    date_of_birth   DATE         NOT NULL,
    gender          VARCHAR(16)  NOT NULL,
    school          VARCHAR(128) NOT NULL,
    programme       VARCHAR(128) NOT NULL,
    enrolment_year  INTEGER      NOT NULL,
    valid_until     DATE         NOT NULL,
    photo           TEXT         NOT NULL DEFAULT '',
    -- FALSE blocks *new* issuance; already-issued VCs are revoked via the status list.
    is_active       BOOLEAN      NOT NULL DEFAULT TRUE,
    cr_dtimes       TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    upd_dtimes      TIMESTAMPTZ
);

-- Optional text fields are NOT NULL DEFAULT '' on purpose: a NULL column value
-- would be rendered literally as "${allergies}" by the Velocity template.
CREATE TABLE IF NOT EXISTS certify.ku_health_cards (
    student_id          VARCHAR(32)  PRIMARY KEY
                        REFERENCES certify.ku_students(student_id) ON DELETE CASCADE,
    blood_group         VARCHAR(8)   NOT NULL DEFAULT '',
    allergies           TEXT         NOT NULL DEFAULT '',
    vaccinations        TEXT         NOT NULL DEFAULT '',
    fitness_for_sports  VARCHAR(16)  NOT NULL DEFAULT 'fit'
                        CHECK (fitness_for_sports IN ('fit', 'unfit')),
    last_checkup_date   DATE,
    issuing_clinic      VARCHAR(128) NOT NULL DEFAULT '',
    cr_dtimes           TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    upd_dtimes          TIMESTAMPTZ
);

-- Credentials issued through the Admin Portal "demo wallet" (POC only: in production the
-- VC lives only in the student's wallet; the issuer keeps just the status-list pointer).
CREATE TABLE IF NOT EXISTS certify.ku_issued_credentials (
    id                    BIGSERIAL    PRIMARY KEY,
    credential_id         VARCHAR(255) NOT NULL UNIQUE,
    student_id            VARCHAR(32)  NOT NULL
                          REFERENCES certify.ku_students(student_id) ON DELETE CASCADE,
    credential_type       VARCHAR(64)  NOT NULL,
    status_list_credential VARCHAR(512),
    status_list_index     BIGINT,
    issued_at             TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    valid_until           VARCHAR(40),
    revoked_at            TIMESTAMPTZ,
    revoked_reason        VARCHAR(256),
    vc_json               JSONB        NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ku_issued_student ON certify.ku_issued_credentials (student_id);

-- Small key/value settings for the Admin Portal (e.g. demo 'activity since' marker).
CREATE TABLE IF NOT EXISTS certify.ku_settings (
    key    VARCHAR(64)  PRIMARY KEY,
    value  VARCHAR(256) NOT NULL
);

-- The verifier desks' anonymous log lives in the verifier's OWN database (ku_verifier),
-- created by 06_ku_verifier_db.sh. The issuer database holds no verification data.
