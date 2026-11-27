-- Inji Verify 1.0.0-rc.1 schema drift (same kind as certify_schema_fix.sql).
--
-- The image's OpenID4VP code expects these vp_submission columns (response-code flow), which the
-- docker-compose init script we started from lacks. Without them every VP submission fails with
-- "column v1_0.response_code does not exist". Matches upstream
-- inji-verify/db_scripts/inji_verify/ddl/verify-vp_submission.sql. Safe to re-run.
\c inji_verify
SET search_path TO verify;
ALTER TABLE vp_submission ADD COLUMN IF NOT EXISTS response_code VARCHAR(200);
ALTER TABLE vp_submission ADD COLUMN IF NOT EXISTS response_code_expiry_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE vp_submission ADD COLUMN IF NOT EXISTS response_code_used BOOLEAN DEFAULT false;
ALTER TABLE vp_submission ALTER COLUMN vp_token DROP NOT NULL;
ALTER TABLE vp_submission ALTER COLUMN presentation_submission DROP NOT NULL;
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_vp_submission_response_code') THEN
    ALTER TABLE vp_submission ADD CONSTRAINT uq_vp_submission_response_code UNIQUE (response_code);
  END IF;
END $$;
CREATE INDEX IF NOT EXISTS idx_vp_submission_response_code ON vp_submission (response_code);
