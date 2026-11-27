-- Upstream drift fix (inji-certify v1.0.0-rc.1).
-- docker-compose-injistack/certify_init.sql still creates status_list_credential.capacity,
-- but the rc.1 image (and db_scripts/inji_certify/ddl) expects capacity_in_kb.
-- Without this, the first revocable (VCDM 2.0) issuance fails with
-- "column slc1_0.capacity_in_kb does not exist". Verified as the ONLY column
-- difference against upstream db_scripts DDL. Idempotent. Apache 2.0.
\c inji_certify postgres

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM information_schema.columns
             WHERE table_schema = 'certify' AND table_name = 'status_list_credential'
               AND column_name = 'capacity') THEN
    ALTER TABLE certify.status_list_credential RENAME COLUMN capacity TO capacity_in_kb;
  END IF;
END $$;
