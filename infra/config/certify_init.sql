CREATE DATABASE inji_certify
  ENCODING = 'UTF8'
  LC_COLLATE = 'en_US.UTF-8'
  LC_CTYPE = 'en_US.UTF-8'
  TABLESPACE = pg_default
  OWNER = postgres
  TEMPLATE  = template0;

COMMENT ON DATABASE inji_certify IS 'certify related data is stored in this database';

\c inji_certify postgres

DROP SCHEMA IF EXISTS certify CASCADE;
CREATE SCHEMA certify;
ALTER SCHEMA certify OWNER TO postgres;
ALTER DATABASE inji_certify SET search_path TO certify,pg_catalog,public;

--- keymanager specific DB changes ---
CREATE TABLE certify.key_alias(
                                  id character varying(36) NOT NULL,
                                  app_id character varying(36) NOT NULL,
                                  ref_id character varying(128),
                                  key_gen_dtimes timestamp,
                                  key_expire_dtimes timestamp,
                                  status_code character varying(36),
                                  lang_code character varying(3),
                                  cr_by character varying(256) NOT NULL,
                                  cr_dtimes timestamp NOT NULL,
                                  upd_by character varying(256),
                                  upd_dtimes timestamp,
                                  is_deleted boolean DEFAULT FALSE,
                                  del_dtimes timestamp,
                                  cert_thumbprint character varying(100),
                                  uni_ident character varying(50),
                                  CONSTRAINT pk_keymals_id PRIMARY KEY (id),
                                  CONSTRAINT uni_ident_const UNIQUE (uni_ident)
);

CREATE TABLE certify.key_policy_def(
                                       app_id character varying(36) NOT NULL,
                                       key_validity_duration smallint,
                                       is_active boolean NOT NULL,
                                       pre_expire_days smallint,
                                       access_allowed character varying(1024),
                                       cr_by character varying(256) NOT NULL,
                                       cr_dtimes timestamp NOT NULL,
                                       upd_by character varying(256),
                                       upd_dtimes timestamp,
                                       is_deleted boolean DEFAULT FALSE,
                                       del_dtimes timestamp,
                                       CONSTRAINT pk_keypdef_id PRIMARY KEY (app_id)
);

CREATE TABLE certify.key_store(
                                  id character varying(36) NOT NULL,
                                  master_key character varying(36) NOT NULL,
                                  private_key character varying(2500) NOT NULL,
                                  certificate_data character varying NOT NULL,
                                  cr_by character varying(256) NOT NULL,
                                  cr_dtimes timestamp NOT NULL,
                                  upd_by character varying(256),
                                  upd_dtimes timestamp,
                                  is_deleted boolean DEFAULT FALSE,
                                  del_dtimes timestamp,
                                  CONSTRAINT pk_keystr_id PRIMARY KEY (id)
);

CREATE TABLE certify.ca_cert_store(
    cert_id character varying(36) NOT NULL,
    cert_subject character varying(500) NOT NULL,
    cert_issuer character varying(500) NOT NULL,
    issuer_id character varying(36) NOT NULL,
    cert_not_before timestamp,
    cert_not_after timestamp,
    crl_uri character varying(120),
    cert_data character varying,
    cert_thumbprint character varying(100),
    cert_serial_no character varying(50),
    partner_domain character varying(36),
    cr_by character varying(256),
    cr_dtimes timestamp,
    upd_by character varying(256),
    upd_dtimes timestamp,
    is_deleted boolean DEFAULT FALSE,
    del_dtimes timestamp,
    ca_cert_type character varying(25),
    CONSTRAINT pk_cacs_id PRIMARY KEY (cert_id),
    CONSTRAINT cert_thumbprint_unique UNIQUE (cert_thumbprint,partner_domain)

);

CREATE TABLE certify.rendering_template (
                                    id varchar(128) NOT NULL,
                                    template VARCHAR NOT NULL,
                                    cr_dtimes timestamp NOT NULL,
                                    upd_dtimes timestamp,
                                    CONSTRAINT pk_svgtmp_id PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS certify.credential_config (
    credential_config_key_id VARCHAR(2048) NOT NULL UNIQUE,
    config_id VARCHAR(255) NOT NULL,
    status VARCHAR(255),
    vc_template VARCHAR,
    doctype VARCHAR,
    sd_jwt_vct VARCHAR,
    context VARCHAR,
    credential_type VARCHAR,
    credential_format VARCHAR(255) NOT NULL,
    did_url VARCHAR,
    key_manager_app_id VARCHAR(36),
    key_manager_ref_id VARCHAR(128),
    signature_algo VARCHAR(36),
    signature_crypto_suite VARCHAR(128),
    sd_claim VARCHAR,
    display JSONB NOT NULL,
    display_order TEXT[] NOT NULL,
    scope VARCHAR(255) NOT NULL,
    cryptographic_binding_methods_supported TEXT[] NOT NULL,
    credential_signing_alg_values_supported TEXT[] NOT NULL,
    proof_types_supported JSONB NOT NULL,
    claims JSONB,
    sd_jwt_claims JSONB,
    mso_mdoc_claims JSONB,
    plugin_configurations JSONB,
    credential_status_purpose TEXT[],
    qr_settings JSONB,
    qr_signature_algo TEXT,
    cr_dtimes TIMESTAMP NOT NULL,
    upd_dtimes TIMESTAMP,
    CONSTRAINT pk_config_id PRIMARY KEY (config_id)
);

CREATE UNIQUE INDEX idx_credential_config_type_context_unique
ON certify.credential_config(credential_type, context, credential_format)
WHERE credential_type IS NOT NULL AND credential_type <> ''
AND context IS NOT NULL AND context <> '';

CREATE UNIQUE INDEX idx_credential_config_sd_jwt_vct_unique
ON certify.credential_config(sd_jwt_vct, credential_format)
WHERE sd_jwt_vct IS NOT NULL and sd_jwt_vct <> '';

CREATE UNIQUE INDEX idx_credential_config_doctype_unique
ON certify.credential_config(doctype, credential_format)
WHERE doctype IS NOT NULL and doctype <> '';


INSERT INTO certify.credential_config (
    credential_config_key_id, config_id, status, vc_template, doctype, sd_jwt_vct,
    context, credential_type, credential_format, did_url, key_manager_app_id, key_manager_ref_id,
    signature_algo, signature_crypto_suite, sd_claim, display, display_order, scope,
    cryptographic_binding_methods_supported, credential_signing_alg_values_supported,
    proof_types_supported, claims, mso_mdoc_claims, plugin_configurations,
    credential_status_purpose, qr_settings, qr_signature_algo, cr_dtimes, upd_dtimes
) VALUES (
    'KUStudentIDCredential',
    gen_random_uuid()::VARCHAR(255),
    'active',
    'ewogICJAY29udGV4dCI6IFsKICAgICJodHRwczovL3d3dy53My5vcmcvbnMvY3JlZGVudGlhbHMvdjIiLAogICAgImh0dHBzOi8vYXNoaW1zdC5naXRodWIuaW8va3UtdmMvY29udGV4dHMva3Utc3R1ZGVudC1pZC1jb250ZXh0Lmpzb24iLAogICAgImh0dHBzOi8vdzNpZC5vcmcvc2VjdXJpdHkvc3VpdGVzL2VkMjU1MTktMjAyMC92MSIKICBdLAogICJpc3N1ZXIiOiAiJHtfaXNzdWVyfSIsCiAgInR5cGUiOiBbCiAgICAiVmVyaWZpYWJsZUNyZWRlbnRpYWwiLAogICAgIktVU3R1ZGVudElEQ3JlZGVudGlhbCIKICBdLAogICJ2YWxpZEZyb20iOiAiJHt2YWxpZEZyb219IiwKICAidmFsaWRVbnRpbCI6ICIke3ZhbGlkX3VudGlsfVQyMzo1OTo1OVoiLAogICJjcmVkZW50aWFsU3ViamVjdCI6IHsKICAgICJpZCI6ICIke19ob2xkZXJJZH0iLAogICAgInN0dWRlbnRfaWQiOiAiJHtzdHVkZW50X2lkfSIsCiAgICAiZnVsbF9uYW1lIjogIiR7ZnVsbF9uYW1lfSIsCiAgICAiZGF0ZV9vZl9iaXJ0aCI6ICIke2RhdGVfb2ZfYmlydGh9IiwKICAgICJnZW5kZXIiOiAiJHtnZW5kZXJ9IiwKICAgICJzY2hvb2wiOiAiJHtzY2hvb2x9IiwKICAgICJwcm9ncmFtbWUiOiAiJHtwcm9ncmFtbWV9IiwKICAgICJlbnJvbG1lbnRfeWVhciI6ICIke2Vucm9sbWVudF95ZWFyfSIsCiAgICAidmFsaWRfdW50aWwiOiAiJHt2YWxpZF91bnRpbH0iLAogICAgInBob3RvIjogIiR7cGhvdG99IgogIH0KfQ==',
    NULL,
    NULL,
    'https://www.w3.org/ns/credentials/v2',
    'KUStudentIDCredential,VerifiableCredential',
    'ldp_vc',
    'did:web:ashimst.github.io:ku-vc',
    'CERTIFY_VC_SIGN_ED25519',
    'ED25519_SIGN',
    'EdDSA',
    'Ed25519Signature2020',
    NULL,
    '[{"name": "KU Student ID Credential", "locale": "en", "logo": {"uri": "https://ashimst.github.io/ku-vc/ku_logo.png", "alt_text": "KU Logo"}, "background_color": "#003366", "text_color": "#FFFFFF"}, {"name": "\u0915\u0947\u092f\u0942 \u0935\u093f\u0926\u094d\u092f\u093e\u0930\u094d\u0925\u0940 \u092a\u0930\u093f\u091a\u092f\u092a\u0924\u094d\u0930", "locale": "ne", "logo": {"uri": "https://ashimst.github.io/ku-vc/ku_logo.png", "alt_text": "KU Logo"}, "background_color": "#003366", "text_color": "#FFFFFF"}]'::JSONB,
    ARRAY['student_id', 'full_name', 'school', 'programme', 'enrolment_year', 'valid_until', 'date_of_birth', 'gender'],
    'ku_student_id_vc_ldp',
    ARRAY['did:jwk'],
    ARRAY['Ed25519Signature2020'],
    '{"jwt": {"proof_signing_alg_values_supported": ["RS256", "ES256"]}}'::JSONB,
    '{"student_id": {"display": [{"name": "Student ID", "locale": "en"}, {"name": "\u0935\u093f\u0926\u094d\u092f\u093e\u0930\u094d\u0925\u0940 \u092a\u0930\u093f\u091a\u092f \u0928\u0902.", "locale": "ne"}]}, "full_name": {"display": [{"name": "Full Name", "locale": "en"}, {"name": "\u092a\u0942\u0930\u093e \u0928\u093e\u092e", "locale": "ne"}]}, "date_of_birth": {"display": [{"name": "Date of Birth", "locale": "en"}, {"name": "\u091c\u0928\u094d\u092e \u092e\u093f\u0924\u093f", "locale": "ne"}]}, "gender": {"display": [{"name": "Gender", "locale": "en"}, {"name": "\u0932\u093f\u0919\u094d\u0917", "locale": "ne"}]}, "school": {"display": [{"name": "School", "locale": "en"}, {"name": "\u0938\u0902\u0915\u093e\u092f", "locale": "ne"}]}, "programme": {"display": [{"name": "Programme", "locale": "en"}, {"name": "\u0915\u093e\u0930\u094d\u092f\u0915\u094d\u0930\u092e", "locale": "ne"}]}, "enrolment_year": {"display": [{"name": "Enrolment Year", "locale": "en"}, {"name": "\u092d\u0930\u094d\u0928\u093e \u0935\u0930\u094d\u0937", "locale": "ne"}]}, "valid_until": {"display": [{"name": "Valid Until", "locale": "en"}, {"name": "\u092e\u093e\u0928\u094d\u092f \u092e\u093f\u0924\u093f", "locale": "ne"}]}, "photo": {"display": [{"name": "Photo", "locale": "en"}, {"name": "\u092b\u094b\u091f\u094b", "locale": "ne"}]}}'::JSONB,
    NULL,
    '[{"mosip.certify.mock.data-provider.csv.identifier-column": "student_id", "mosip.certify.mock.data-provider.csv.data-columns": "student_id,full_name,date_of_birth,gender,school,programme,enrolment_year,valid_until,photo,blood_group,allergies,vaccinations,fitness_for_sports,last_checkup_date,issuing_clinic", "mosip.certify.mock.data-provider.csv-registry-uri": "/home/mosip/config/ku_combined.csv"}]'::JSONB,
    ARRAY['revocation'],
    '[{"Student ID": "${student_id}", "Full Name": "${full_name}", "School": "${school}"}]'::JSONB,
    'EdDSA',
    NOW(),
    NULL
);

INSERT INTO certify.credential_config (
    credential_config_key_id, config_id, status, vc_template, doctype, sd_jwt_vct,
    context, credential_type, credential_format, did_url, key_manager_app_id, key_manager_ref_id,
    signature_algo, signature_crypto_suite, sd_claim, display, display_order, scope,
    cryptographic_binding_methods_supported, credential_signing_alg_values_supported,
    proof_types_supported, claims, mso_mdoc_claims, plugin_configurations,
    credential_status_purpose, qr_settings, qr_signature_algo, cr_dtimes, upd_dtimes
) VALUES (
    'KUStudentHealthCredential',
    gen_random_uuid()::VARCHAR(255),
    'active',
    'ewogICJAY29udGV4dCI6IFsKICAgICJodHRwczovL3d3dy53My5vcmcvbnMvY3JlZGVudGlhbHMvdjIiLAogICAgImh0dHBzOi8vYXNoaW1zdC5naXRodWIuaW8va3UtdmMvY29udGV4dHMva3Utc3R1ZGVudC1oZWFsdGgtY29udGV4dC5qc29uIiwKICAgICJodHRwczovL3czaWQub3JnL3NlY3VyaXR5L3N1aXRlcy9lZDI1NTE5LTIwMjAvdjEiCiAgXSwKICAiaXNzdWVyIjogIiR7X2lzc3Vlcn0iLAogICJ0eXBlIjogWwogICAgIlZlcmlmaWFibGVDcmVkZW50aWFsIiwKICAgICJLVVN0dWRlbnRIZWFsdGhDcmVkZW50aWFsIgogIF0sCiAgInZhbGlkRnJvbSI6ICIke3ZhbGlkRnJvbX0iLAogICJ2YWxpZFVudGlsIjogIiR7dmFsaWRVbnRpbH0iLAogICJjcmVkZW50aWFsU3ViamVjdCI6IHsKICAgICJpZCI6ICIke19ob2xkZXJJZH0iLAogICAgInN0dWRlbnRfaWQiOiAiJHtzdHVkZW50X2lkfSIsCiAgICAiYmxvb2RfZ3JvdXAiOiAiJHtibG9vZF9ncm91cH0iLAogICAgImFsbGVyZ2llcyI6ICIke2FsbGVyZ2llc30iLAogICAgInZhY2NpbmF0aW9ucyI6ICIke3ZhY2NpbmF0aW9uc30iLAogICAgImZpdG5lc3NfZm9yX3Nwb3J0cyI6ICIke2ZpdG5lc3NfZm9yX3Nwb3J0c30iLAogICAgImxhc3RfY2hlY2t1cF9kYXRlIjogIiR7bGFzdF9jaGVja3VwX2RhdGV9IiwKICAgICJpc3N1aW5nX2NsaW5pYyI6ICIke2lzc3VpbmdfY2xpbmljfSIKICB9Cn0=',
    NULL,
    NULL,
    'https://www.w3.org/ns/credentials/v2',
    'KUStudentHealthCredential,VerifiableCredential',
    'ldp_vc',
    'did:web:ashimst.github.io:ku-vc',
    'CERTIFY_VC_SIGN_ED25519',
    'ED25519_SIGN',
    'EdDSA',
    'Ed25519Signature2020',
    NULL,
    '[{"name": "KU Student Health Card", "locale": "en", "logo": {"uri": "https://ashimst.github.io/ku-vc/ku_logo.png", "alt_text": "KU Logo"}, "background_color": "#0B5345", "text_color": "#FFFFFF"}, {"name": "\u0915\u0947\u092f\u0942 \u0935\u093f\u0926\u094d\u092f\u093e\u0930\u094d\u0925\u0940 \u0938\u094d\u0935\u093e\u0938\u094d\u0925\u094d\u092f \u0915\u093e\u0930\u094d\u0921", "locale": "ne", "logo": {"uri": "https://ashimst.github.io/ku-vc/ku_logo.png", "alt_text": "KU Logo"}, "background_color": "#0B5345", "text_color": "#FFFFFF"}]'::JSONB,
    ARRAY['student_id', 'blood_group', 'fitness_for_sports', 'allergies', 'vaccinations', 'last_checkup_date', 'issuing_clinic'],
    'ku_student_health_vc_ldp',
    ARRAY['did:jwk'],
    ARRAY['Ed25519Signature2020'],
    '{"jwt": {"proof_signing_alg_values_supported": ["RS256", "ES256"]}}'::JSONB,
    '{"student_id": {"display": [{"name": "Student ID", "locale": "en"}, {"name": "\u0935\u093f\u0926\u094d\u092f\u093e\u0930\u094d\u0925\u0940 \u092a\u0930\u093f\u091a\u092f \u0928\u0902.", "locale": "ne"}]}, "blood_group": {"display": [{"name": "Blood Group", "locale": "en"}, {"name": "\u0930\u0915\u094d\u0924 \u0938\u092e\u0942\u0939", "locale": "ne"}]}, "allergies": {"display": [{"name": "Allergies", "locale": "en"}, {"name": "\u090f\u0932\u0930\u094d\u091c\u0940", "locale": "ne"}]}, "vaccinations": {"display": [{"name": "Vaccinations", "locale": "en"}, {"name": "\u0916\u094b\u092a \u0935\u093f\u0935\u0930\u0923", "locale": "ne"}]}, "fitness_for_sports": {"display": [{"name": "Fitness for Sports", "locale": "en"}, {"name": "\u0916\u0947\u0932\u0915\u0941\u0926 \u092f\u094b\u0917\u094d\u092f\u0924\u093e", "locale": "ne"}]}, "last_checkup_date": {"display": [{"name": "Last Checkup Date", "locale": "en"}, {"name": "\u092a\u091b\u093f\u0932\u094d\u0932\u094b \u091c\u093e\u0901\u091a \u092e\u093f\u0924\u093f", "locale": "ne"}]}, "issuing_clinic": {"display": [{"name": "Issuing Clinic", "locale": "en"}, {"name": "\u091c\u093e\u0930\u0940 \u0917\u0930\u094d\u0928\u0947 \u0915\u094d\u0932\u093f\u0928\u093f\u0915", "locale": "ne"}]}}'::JSONB,
    NULL,
    '[{"mosip.certify.mock.data-provider.csv.identifier-column": "student_id", "mosip.certify.mock.data-provider.csv.data-columns": "student_id,full_name,date_of_birth,gender,school,programme,enrolment_year,valid_until,photo,blood_group,allergies,vaccinations,fitness_for_sports,last_checkup_date,issuing_clinic", "mosip.certify.mock.data-provider.csv-registry-uri": "/home/mosip/config/ku_combined.csv"}]'::JSONB,
    ARRAY['revocation'],
    '[{"Student ID": "${student_id}", "Blood Group": "${blood_group}", "Fitness": "${fitness_for_sports}"}]'::JSONB,
    'EdDSA',
    NOW(),
    NULL
);

INSERT INTO certify.credential_config (
    credential_config_key_id, config_id, status, vc_template, doctype, sd_jwt_vct,
    context, credential_type, credential_format, did_url, key_manager_app_id, key_manager_ref_id,
    signature_algo, signature_crypto_suite, sd_claim, display, display_order, scope,
    cryptographic_binding_methods_supported, credential_signing_alg_values_supported,
    proof_types_supported, claims, mso_mdoc_claims, plugin_configurations,
    credential_status_purpose, qr_settings, qr_signature_algo, cr_dtimes, upd_dtimes
) VALUES (
    'KUStudentFitnessCredential',
    gen_random_uuid()::VARCHAR(255),
    'active',
    'ewogICJAY29udGV4dCI6IFsKICAgICJodHRwczovL3d3dy53My5vcmcvbnMvY3JlZGVudGlhbHMvdjIiLAogICAgImh0dHBzOi8vYXNoaW1zdC5naXRodWIuaW8va3UtdmMvY29udGV4dHMva3Utc3R1ZGVudC1maXRuZXNzLWNvbnRleHQuanNvbiIsCiAgICAiaHR0cHM6Ly93M2lkLm9yZy9zZWN1cml0eS9zdWl0ZXMvZWQyNTUxOS0yMDIwL3YxIgogIF0sCiAgImlzc3VlciI6ICIke19pc3N1ZXJ9IiwKICAidHlwZSI6IFsKICAgICJWZXJpZmlhYmxlQ3JlZGVudGlhbCIsCiAgICAiS1VTdHVkZW50Rml0bmVzc0NyZWRlbnRpYWwiCiAgXSwKICAidmFsaWRGcm9tIjogIiR7dmFsaWRGcm9tfSIsCiAgInZhbGlkVW50aWwiOiAiJHt2YWxpZF91bnRpbH1UMjM6NTk6NTlaIiwKICAiY3JlZGVudGlhbFN1YmplY3QiOiB7CiAgICAiaWQiOiAiJHtfaG9sZGVySWR9IiwKICAgICJzdHVkZW50X2lkIjogIiR7c3R1ZGVudF9pZH0iLAogICAgImZ1bGxfbmFtZSI6ICIke2Z1bGxfbmFtZX0iLAogICAgInNjaG9vbCI6ICIke3NjaG9vbH0iLAogICAgInZhbGlkX3VudGlsIjogIiR7dmFsaWRfdW50aWx9IiwKICAgICJmaXRuZXNzX2Zvcl9zcG9ydHMiOiAiJHtmaXRuZXNzX2Zvcl9zcG9ydHN9IgogIH0KfQ==',
    NULL,
    NULL,
    'https://www.w3.org/ns/credentials/v2',
    'KUStudentFitnessCredential,VerifiableCredential',
    'ldp_vc',
    'did:web:ashimst.github.io:ku-vc',
    'CERTIFY_VC_SIGN_ED25519',
    'ED25519_SIGN',
    'EdDSA',
    'Ed25519Signature2020',
    NULL,
    '[{"name": "KU Student Fitness Credential", "locale": "en", "logo": {"uri": "https://ashimst.github.io/ku-vc/ku_logo.png", "alt_text": "KU Logo"}, "background_color": "#1B4F72", "text_color": "#FFFFFF"}, {"name": "\u0915\u0947\u092f\u0942 \u0935\u093f\u0926\u094d\u092f\u093e\u0930\u094d\u0925\u0940 \u0916\u0947\u0932\u0915\u0941\u0926 \u092f\u094b\u0917\u094d\u092f\u0924\u093e \u092a\u094d\u0930\u092e\u093e\u0923\u092a\u0924\u094d\u0930", "locale": "ne", "logo": {"uri": "https://ashimst.github.io/ku-vc/ku_logo.png", "alt_text": "KU Logo"}, "background_color": "#1B4F72", "text_color": "#FFFFFF"}]'::JSONB,
    ARRAY['student_id', 'full_name', 'school', 'valid_until', 'fitness_for_sports'],
    'ku_student_fitness_vc_ldp',
    ARRAY['did:jwk'],
    ARRAY['Ed25519Signature2020'],
    '{"jwt": {"proof_signing_alg_values_supported": ["RS256", "ES256"]}}'::JSONB,
    '{"student_id": {"display": [{"name": "Student ID", "locale": "en"}, {"name": "\u0935\u093f\u0926\u094d\u092f\u093e\u0930\u094d\u0925\u0940 \u092a\u0930\u093f\u091a\u092f \u0928\u0902.", "locale": "ne"}]}, "full_name": {"display": [{"name": "Full Name", "locale": "en"}, {"name": "\u092a\u0942\u0930\u093e \u0928\u093e\u092e", "locale": "ne"}]}, "school": {"display": [{"name": "School", "locale": "en"}, {"name": "\u0938\u0902\u0915\u093e\u092f", "locale": "ne"}]}, "valid_until": {"display": [{"name": "Valid Until", "locale": "en"}, {"name": "\u092e\u093e\u0928\u094d\u092f \u092e\u093f\u0924\u093f", "locale": "ne"}]}, "fitness_for_sports": {"display": [{"name": "Fitness for Sports", "locale": "en"}, {"name": "\u0916\u0947\u0932\u0915\u0941\u0926 \u092f\u094b\u0917\u094d\u092f\u0924\u093e", "locale": "ne"}]}}'::JSONB,
    NULL,
    '[{"mosip.certify.mock.data-provider.csv.identifier-column": "student_id", "mosip.certify.mock.data-provider.csv.data-columns": "student_id,full_name,date_of_birth,gender,school,programme,enrolment_year,valid_until,photo,blood_group,allergies,vaccinations,fitness_for_sports,last_checkup_date,issuing_clinic", "mosip.certify.mock.data-provider.csv-registry-uri": "/home/mosip/config/ku_combined.csv"}]'::JSONB,
    ARRAY['revocation'],
    '[{"Student ID": "${student_id}", "Fitness": "${fitness_for_sports}", "Valid Until": "${valid_until}"}]'::JSONB,
    'EdDSA',
    NOW(),
    NULL
);

INSERT INTO certify.key_policy_def(APP_ID,KEY_VALIDITY_DURATION,PRE_EXPIRE_DAYS,ACCESS_ALLOWED,IS_ACTIVE,CR_BY,CR_DTIMES) VALUES('ROOT', 2920, 1125, 'NA', true, 'mosipadmin', now());
INSERT INTO certify.key_policy_def(APP_ID,KEY_VALIDITY_DURATION,PRE_EXPIRE_DAYS,ACCESS_ALLOWED,IS_ACTIVE,CR_BY,CR_DTIMES) VALUES('CERTIFY_SERVICE', 1095, 60, 'NA', true, 'mosipadmin', now());
INSERT INTO certify.key_policy_def(APP_ID,KEY_VALIDITY_DURATION,PRE_EXPIRE_DAYS,ACCESS_ALLOWED,IS_ACTIVE,CR_BY,CR_DTIMES) VALUES('CERTIFY_PARTNER', 1095, 60, 'NA', true, 'mosipadmin', now());
INSERT INTO certify.key_policy_def(APP_ID,KEY_VALIDITY_DURATION,PRE_EXPIRE_DAYS,ACCESS_ALLOWED,IS_ACTIVE,CR_BY,CR_DTIMES) VALUES('CERTIFY_VC_SIGN_RSA', 1095, 60, 'NA', true, 'mosipadmin', now());
INSERT INTO certify.key_policy_def(APP_ID,KEY_VALIDITY_DURATION,PRE_EXPIRE_DAYS,ACCESS_ALLOWED,IS_ACTIVE,CR_BY,CR_DTIMES) VALUES('CERTIFY_VC_SIGN_ED25519', 1095, 60, 'NA', true, 'mosipadmin', now());
INSERT INTO certify.key_policy_def(APP_ID,KEY_VALIDITY_DURATION,PRE_EXPIRE_DAYS,ACCESS_ALLOWED,IS_ACTIVE,CR_BY,CR_DTIMES) VALUES('BASE', 1095, 60, 'NA', true, 'mosipadmin', now());
INSERT INTO certify.key_policy_def(APP_ID,KEY_VALIDITY_DURATION,PRE_EXPIRE_DAYS,ACCESS_ALLOWED,IS_ACTIVE,CR_BY,CR_DTIMES) VALUES('CERTIFY_VC_SIGN_EC_K1', 1095, 60, 'NA', true, 'mosipadmin', now());
INSERT INTO certify.key_policy_def(APP_ID,KEY_VALIDITY_DURATION,PRE_EXPIRE_DAYS,ACCESS_ALLOWED,IS_ACTIVE,CR_BY,CR_DTIMES) VALUES('CERTIFY_VC_SIGN_EC_R1', 1095, 60, 'NA', true, 'mosipadmin', now());

CREATE TYPE credential_status_enum AS ENUM ('AVAILABLE', 'FULL');

-- Create status_list_credential table
CREATE TABLE certify.status_list_credential (
    id VARCHAR(255) PRIMARY KEY,          -- The unique ID (URL/DID/URN) extracted from the VC's 'id' field.
    vc_document VARCHAR NOT NULL,           -- Stores the entire Verifiable Credential JSON document.
    credential_type VARCHAR(100) NOT NULL, -- Type of the status list (e.g., 'StatusList2021Credential')
    status_purpose VARCHAR(100),             -- Intended purpose of this list within the system (e.g., 'revocation', 'suspension', 'general'). NULLABLE.
    capacity BIGINT,                        --- length of status list
    credential_status credential_status_enum, -- Use the created ENUM type here
    cr_dtimes timestamp NOT NULL default now(),
    upd_dtimes timestamp                    -- When this VC record was last updated in the system
);


CREATE INDEX IF NOT EXISTS idx_slc_status_purpose ON certify.status_list_credential(status_purpose);
CREATE INDEX IF NOT EXISTS idx_slc_credential_type ON certify.status_list_credential(credential_type);
CREATE INDEX IF NOT EXISTS idx_slc_credential_status ON certify.status_list_credential(credential_status);
CREATE INDEX IF NOT EXISTS idx_slc_cr_dtimes ON certify.status_list_credential(cr_dtimes);

-- Create the ledger table
CREATE TABLE certify.ledger (
    id SERIAL PRIMARY KEY,                          -- Auto-incrementing serial primary key
    credential_id VARCHAR(255),            -- Unique ID of the Verifiable Credential WHOSE STATUS IS BEING TRACKED
    issuer_id VARCHAR(255) NOT NULL,                -- Issuer of the TRACKED credential
    issuance_date TIMESTAMP NOT NULL,                -- Issuance date of the TRACKED credential
    expiration_date TIMESTAMP,                    -- Expiration date of the TRACKED credential, if any
    credential_type VARCHAR(100) NOT NULL,          -- Type of the TRACKED credential (e.g., 'VerifiableId')
    indexed_attributes JSONB,                       -- Optional searchable attributes from the TRACKED credential
    credential_status_details JSONB NOT NULL DEFAULT '[]'::jsonb,    -- Stores a list of status objects for this credential, defaults to an empty array.
    cr_dtimes TIMESTAMP NOT NULL DEFAULT NOW(),     -- Creation timestamp of this ledger entry for the tracked credential

    -- Constraints
    CONSTRAINT uq_ledger_tracked_credential_id UNIQUE (credential_id), -- Ensure tracked credential_id is unique
    CONSTRAINT ensure_credential_status_details_is_array CHECK (jsonb_typeof(credential_status_details) = 'array') -- Ensure it's always a JSON array
);


CREATE INDEX IF NOT EXISTS idx_ledger_credential_id ON certify.ledger(credential_id);
CREATE INDEX IF NOT EXISTS idx_ledger_issuer_id ON certify.ledger(issuer_id);
CREATE INDEX IF NOT EXISTS idx_ledger_credential_type ON certify.ledger(credential_type);
CREATE INDEX IF NOT EXISTS idx_ledger_issuance_date ON certify.ledger(issuance_date);
CREATE INDEX IF NOT EXISTS idx_ledger_expiration_date ON certify.ledger(expiration_date);
CREATE INDEX IF NOT EXISTS idx_ledger_cr_dtimes ON certify.ledger(cr_dtimes);
CREATE INDEX IF NOT EXISTS idx_gin_ledger_indexed_attrs ON certify.ledger USING GIN (indexed_attributes);
CREATE INDEX IF NOT EXISTS idx_gin_ledger_status_details ON certify.ledger USING GIN (credential_status_details);

CREATE TABLE IF NOT EXISTS certify.credential_status_transaction (
    transaction_log_id SERIAL PRIMARY KEY,        -- Unique ID for this transaction log entry
    credential_id VARCHAR(255), -- The ID of the credential this transaction pertains to (should exist in ledger.credential_id)
    status_purpose VARCHAR(100),                  -- The purpose of this status update
    status_value boolean,                         -- The status value (true/false)
    status_list_credential_id VARCHAR(255),       -- The ID of the status list credential involved, if any
    status_list_index BIGINT,                     -- The index on the status list, if any
    cr_dtimes TIMESTAMP NOT NULL DEFAULT NOW(),   -- Creation timestamp
    processed_dtimes TIMESTAMP,                      -- Timestamp when processed by status list batch job
    is_processed BOOLEAN NOT NULL DEFAULT FALSE   -- Indicates if processed by status list batch job
);

CREATE INDEX IF NOT EXISTS idx_cst_is_processed_created ON certify.credential_status_transaction (is_processed, cr_dtimes);

CREATE TABLE certify.status_list_available_indices (
    id SERIAL PRIMARY KEY,                         -- Serial primary key
    status_list_credential_id VARCHAR(255) NOT NULL, -- References status_list_credential.id
    list_index BIGINT NOT NULL,                    -- The numerical index within the status list
    is_assigned BOOLEAN NOT NULL DEFAULT FALSE,   -- Flag indicating if this index has been assigned
    cr_dtimes TIMESTAMP NOT NULL DEFAULT NOW(),   -- Creation timestamp
    upd_dtimes TIMESTAMP,                          -- Update timestamp

    -- Foreign key constraint
    CONSTRAINT fk_status_list_credential
        FOREIGN KEY(status_list_credential_id)
        REFERENCES certify.status_list_credential(id)
        ON DELETE CASCADE -- If a status list credential is deleted, its available index entries are also deleted.
        ON UPDATE CASCADE, -- If the ID of a status list credential changes, update it here too.

    -- Unique constraint to ensure each index within a list is represented only once
    CONSTRAINT uq_list_id_and_index
        UNIQUE (status_list_credential_id, list_index)
);

CREATE INDEX IF NOT EXISTS idx_sla_available_indices
    ON certify.status_list_available_indices (status_list_credential_id, is_assigned, list_index)
    WHERE is_assigned = FALSE;

-- Additional indexes for performance
CREATE INDEX IF NOT EXISTS idx_sla_status_list_credential_id ON certify.status_list_available_indices(status_list_credential_id);
CREATE INDEX IF NOT EXISTS idx_sla_is_assigned ON certify.status_list_available_indices(is_assigned);
CREATE INDEX IF NOT EXISTS idx_sla_list_index ON certify.status_list_available_indices(list_index);
CREATE INDEX IF NOT EXISTS idx_sla_cr_dtimes ON certify.status_list_available_indices(cr_dtimes);

CREATE TABLE IF NOT EXISTS certify.shedlock (
  name VARCHAR(64),
  lock_until TIMESTAMPTZ(3) NOT NULL,
  locked_at TIMESTAMPTZ(3) NOT NULL,
  locked_by VARCHAR(255) NOT NULL,
  PRIMARY KEY (name)
);

-- This script creates the iar_session table for Interactive Authorization Request functionality

CREATE TABLE IF NOT EXISTS certify.iar_session (
                                                   id SERIAL PRIMARY KEY,
                                                   auth_session VARCHAR(128) NOT NULL UNIQUE,
    transaction_id VARCHAR(64) NOT NULL,
    request_id VARCHAR(64),
    verify_nonce VARCHAR(64),
    expires_at TIMESTAMP NOT NULL,
    client_id VARCHAR(128),
    scope VARCHAR(128),
    authorization_code VARCHAR(128) UNIQUE,
    response_uri VARCHAR(512),
    code_challenge VARCHAR(128),
    code_challenge_method VARCHAR(10),
    code_issued_at TIMESTAMP,
    is_code_used BOOLEAN NOT NULL DEFAULT FALSE,
    code_used_at TIMESTAMP,
    cr_dtimes TIMESTAMP NOT NULL DEFAULT NOW(),
    identity_data TEXT
    );

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_iar_session_auth_session ON certify.iar_session(auth_session);
CREATE INDEX IF NOT EXISTS idx_iar_session_authorization_code ON certify.iar_session(authorization_code);
CREATE INDEX IF NOT EXISTS idx_iar_session_request_id ON certify.iar_session(request_id);
CREATE INDEX IF NOT EXISTS idx_iar_session_expires_at ON certify.iar_session(expires_at);
CREATE INDEX IF NOT EXISTS idx_iar_session_authorization_code_used ON certify.iar_session(authorization_code, is_code_used) WHERE authorization_code IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_iar_session_scope ON certify.iar_session(scope);
CREATE INDEX IF NOT EXISTS idx_iar_session_transaction_id ON certify.iar_session(transaction_id);

-- =====================================================
-- inji-verify library tables (embedded in certify-service)
-- These tables support Presentation During Issuance (VP request/submission)
-- =====================================================

CREATE TABLE IF NOT EXISTS certify.authorization_request_details (
    request_id      character varying(40) NOT NULL,
    transaction_id  character varying(40) NOT NULL,
    authorization_details text NOT NULL,
    expires_at      bigint NOT NULL,
    CONSTRAINT pk_authorization_request_details PRIMARY KEY (request_id)
);

COMMENT ON TABLE certify.authorization_request_details IS 'Stores VP authorization request details created by the embedded inji-verify library';
COMMENT ON COLUMN certify.authorization_request_details.request_id IS 'Unique request ID for the VP authorization request';
COMMENT ON COLUMN certify.authorization_request_details.transaction_id IS 'Transaction ID linking this request to the issuance session';
COMMENT ON COLUMN certify.authorization_request_details.authorization_details IS 'JSON blob containing full OpenID4VP authorization request details';
COMMENT ON COLUMN certify.authorization_request_details.expires_at IS 'Epoch-millis expiry of the authorization request';

CREATE INDEX IF NOT EXISTS idx_ard_transaction_id ON certify.authorization_request_details (transaction_id);

CREATE TABLE IF NOT EXISTS certify.vc_submission (
    transaction_id character varying(40) NOT NULL,
    vc             text NOT NULL
);

COMMENT ON TABLE certify.vc_submission IS 'Stores individual VC results from VP verification by the embedded inji-verify library';
COMMENT ON COLUMN certify.vc_submission.transaction_id IS 'Transaction ID linking the VC result to the issuance session';
COMMENT ON COLUMN certify.vc_submission.vc IS 'Base64-encoded or JSON VC extracted from the verified VP token';

CREATE INDEX IF NOT EXISTS idx_vc_submission_transaction_id ON certify.vc_submission (transaction_id);

CREATE TABLE IF NOT EXISTS certify.vp_submission (
    request_id              character varying(40) NOT NULL,
    vp_token                VARCHAR NULL,
    presentation_submission text NULL,
    error                   character varying(100) NULL,
    error_description       character varying(200) NULL,
    response_code           character varying(200) NULL,
    response_code_expiry_at TIMESTAMP WITH TIME ZONE NULL,
    response_code_used      boolean DEFAULT false,
    CONSTRAINT pk_vp_submission PRIMARY KEY (request_id),
    CONSTRAINT uq_vp_submission_response_code UNIQUE (response_code)
);

COMMENT ON TABLE certify.vp_submission IS 'Stores VP token submissions received by the embedded inji-verify library';
COMMENT ON COLUMN certify.vp_submission.request_id IS 'Foreign key to authorization_request_details.request_id';
COMMENT ON COLUMN certify.vp_submission.vp_token IS 'The VP token submitted by the wallet';
COMMENT ON COLUMN certify.vp_submission.presentation_submission IS 'JSON presentation_submission descriptor from the wallet';
COMMENT ON COLUMN certify.vp_submission.error IS 'Error code if the wallet reported an error';
COMMENT ON COLUMN certify.vp_submission.error_description IS 'Human-readable error description from the wallet';
COMMENT ON COLUMN certify.vp_submission.response_code IS 'Response code for same-device flows (not used in certify)';
COMMENT ON COLUMN certify.vp_submission.response_code_expiry_at IS 'Expiry of the response code';
COMMENT ON COLUMN certify.vp_submission.response_code_used IS 'Whether the response code has been consumed';

CREATE INDEX IF NOT EXISTS idx_vp_submission_response_code ON certify.vp_submission (response_code);

