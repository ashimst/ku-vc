#!/usr/bin/env python3
"""
Builds ~/ku-vc/infra/config/certify_init.sql from the upstream schema,
replacing FarmerCredential with KUStudentIDCredential, KUStudentHealthCredential,
and KUStudentFitnessCredential.

Also writes certify_vcdm2_migrate.sql: an in-place UPDATE of the three
credential_config rows for an already-initialised database (keeps signing keys).

Credentials use the W3C VC Data Model 2.0 context because Inji Certify
1.0.0-rc.1 only appends `credentialStatus` (Bitstring Status List revocation)
when the configured context contains https://www.w3.org/ns/credentials/v2.
Apache 2.0 License
"""
import base64
import json
from pathlib import Path

UPSTREAM_SQL = Path("/home/acer/inji-upstream/inji-certify/docker-compose/docker-compose-injistack/certify_init.sql")
OUT_SQL = Path("/home/acer/ku-vc/infra/config/certify_init.sql")
DID_URL = "did:web:ashimst.github.io:ku-vc"
LOGO_URL = "https://ashimst.github.io/ku-vc/ku_logo.png"
VC_CONTEXT = "https://www.w3.org/ns/credentials/v2"
MIGRATE_SQL = Path("/home/acer/ku-vc/infra/config/certify_vcdm2_migrate.sql")


def b64_template(obj: dict) -> str:
    return base64.b64encode(json.dumps(obj, indent=2).encode("utf-8")).decode("ascii")


def make_insert(
    key_id: str,
    vc_type: str,
    context_url: str,
    template_obj: dict,
    scope: str,
    display_en: str,
    display_ne: str,
    bg_color: str,
    display_order: list,
    claims_meta: dict,
    qr_settings: list,
) -> str:
    tpl_b64 = b64_template(template_obj)
    display_json = json.dumps([
        {
            "name": display_en,
            "locale": "en",
            "logo": {"uri": LOGO_URL, "alt_text": "KU Logo"},
            "background_color": bg_color,
            "text_color": "#FFFFFF",
        },
        {
            "name": display_ne,
            "locale": "ne",
            "logo": {"uri": LOGO_URL, "alt_text": "KU Logo"},
            "background_color": bg_color,
            "text_color": "#FFFFFF",
        },
    ])
    display_order_sql = "ARRAY[" + ", ".join(f"'{c}'" for c in display_order) + "]"
    claims_json = json.dumps(claims_meta)
    plugin_cfg = json.dumps([{
        "mosip.certify.mock.data-provider.csv.identifier-column": "student_id",
        "mosip.certify.mock.data-provider.csv.data-columns": "student_id,full_name,date_of_birth,gender,school,programme,enrolment_year,valid_until,photo,blood_group,allergies,vaccinations,fitness_for_sports,last_checkup_date,issuing_clinic",
        "mosip.certify.mock.data-provider.csv-registry-uri": "/home/mosip/config/ku_combined.csv",
    }])
    qr_json = json.dumps(qr_settings)
    contexts_csv = VC_CONTEXT

    return f"""
INSERT INTO certify.credential_config (
    credential_config_key_id, config_id, status, vc_template, doctype, sd_jwt_vct,
    context, credential_type, credential_format, did_url, key_manager_app_id, key_manager_ref_id,
    signature_algo, signature_crypto_suite, sd_claim, display, display_order, scope,
    cryptographic_binding_methods_supported, credential_signing_alg_values_supported,
    proof_types_supported, claims, mso_mdoc_claims, plugin_configurations,
    credential_status_purpose, qr_settings, qr_signature_algo, cr_dtimes, upd_dtimes
) VALUES (
    '{key_id}',
    gen_random_uuid()::VARCHAR(255),
    'active',
    '{tpl_b64}',
    NULL,
    NULL,
    '{contexts_csv}',
    '{vc_type},VerifiableCredential',
    'ldp_vc',
    '{DID_URL}',
    'CERTIFY_VC_SIGN_ED25519',
    'ED25519_SIGN',
    'EdDSA',
    'Ed25519Signature2020',
    NULL,
    '{display_json}'::JSONB,
    {display_order_sql},
    '{scope}',
    ARRAY['did:jwk'],
    ARRAY['Ed25519Signature2020'],
    '{{"jwt": {{"proof_signing_alg_values_supported": ["RS256", "ES256"]}}}}'::JSONB,
    '{claims_json}'::JSONB,
    NULL,
    '{plugin_cfg}'::JSONB,
    ARRAY['revocation'],
    '{qr_json}'::JSONB,
    'EdDSA',
    NOW(),
    NULL
);
"""


def main():
    raw = UPSTREAM_SQL.read_text(encoding="utf-8")
    # Remove the stock FarmerCredential INSERT block (from 'INSERT INTO certify.credential_config' to ');\n\nINSERT INTO certify.key_policy_def')
    start_marker = "INSERT INTO certify.credential_config ("
    end_marker = "INSERT INTO certify.key_policy_def"
    s_idx = raw.index(start_marker)
    e_idx = raw.index(end_marker)
    prefix = raw[:s_idx]
    suffix = raw[e_idx:]

    id_tpl = {
        "@context": [
            VC_CONTEXT,
            "https://ashimst.github.io/ku-vc/contexts/ku-student-id-context.json",
            "https://w3id.org/security/suites/ed25519-2020/v1",
        ],
        "issuer": "${_issuer}",
        "type": ["VerifiableCredential", "KUStudentIDCredential"],
        "validFrom": "${validFrom}",
        "validUntil": "${valid_until}T23:59:59Z",
        "credentialSubject": {
            "id": "${_holderId}",
            "student_id": "${student_id}",
            "full_name": "${full_name}",
            "date_of_birth": "${date_of_birth}",
            "gender": "${gender}",
            "school": "${school}",
            "programme": "${programme}",
            "enrolment_year": "${enrolment_year}",
            "valid_until": "${valid_until}",
            "photo": "${photo}",
        },
    }
    id_claims = {
        "student_id": {"display": [{"name": "Student ID", "locale": "en"}, {"name": "विद्यार्थी परिचय नं.", "locale": "ne"}]},
        "full_name": {"display": [{"name": "Full Name", "locale": "en"}, {"name": "पूरा नाम", "locale": "ne"}]},
        "date_of_birth": {"display": [{"name": "Date of Birth", "locale": "en"}, {"name": "जन्म मिति", "locale": "ne"}]},
        "gender": {"display": [{"name": "Gender", "locale": "en"}, {"name": "लिङ्ग", "locale": "ne"}]},
        "school": {"display": [{"name": "School", "locale": "en"}, {"name": "संकाय", "locale": "ne"}]},
        "programme": {"display": [{"name": "Programme", "locale": "en"}, {"name": "कार्यक्रम", "locale": "ne"}]},
        "enrolment_year": {"display": [{"name": "Enrolment Year", "locale": "en"}, {"name": "भर्ना वर्ष", "locale": "ne"}]},
        "valid_until": {"display": [{"name": "Valid Until", "locale": "en"}, {"name": "मान्य मिति", "locale": "ne"}]},
        "photo": {"display": [{"name": "Photo", "locale": "en"}, {"name": "फोटो", "locale": "ne"}]},
    }

    health_tpl = {
        "@context": [
            VC_CONTEXT,
            "https://ashimst.github.io/ku-vc/contexts/ku-student-health-context.json",
            "https://w3id.org/security/suites/ed25519-2020/v1",
        ],
        "issuer": "${_issuer}",
        "type": ["VerifiableCredential", "KUStudentHealthCredential"],
        "validFrom": "${validFrom}",
        "validUntil": "${validUntil}",
        "credentialSubject": {
            "id": "${_holderId}",
            "student_id": "${student_id}",
            "blood_group": "${blood_group}",
            "allergies": "${allergies}",
            "vaccinations": "${vaccinations}",
            "fitness_for_sports": "${fitness_for_sports}",
            "last_checkup_date": "${last_checkup_date}",
            "issuing_clinic": "${issuing_clinic}",
        },
    }
    health_claims = {
        "student_id": {"display": [{"name": "Student ID", "locale": "en"}, {"name": "विद्यार्थी परिचय नं.", "locale": "ne"}]},
        "blood_group": {"display": [{"name": "Blood Group", "locale": "en"}, {"name": "रक्त समूह", "locale": "ne"}]},
        "allergies": {"display": [{"name": "Allergies", "locale": "en"}, {"name": "एलर्जी", "locale": "ne"}]},
        "vaccinations": {"display": [{"name": "Vaccinations", "locale": "en"}, {"name": "खोप विवरण", "locale": "ne"}]},
        "fitness_for_sports": {"display": [{"name": "Fitness for Sports", "locale": "en"}, {"name": "खेलकुद योग्यता", "locale": "ne"}]},
        "last_checkup_date": {"display": [{"name": "Last Checkup Date", "locale": "en"}, {"name": "पछिल्लो जाँच मिति", "locale": "ne"}]},
        "issuing_clinic": {"display": [{"name": "Issuing Clinic", "locale": "en"}, {"name": "जारी गर्ने क्लिनिक", "locale": "ne"}]},
    }

    fitness_tpl = {
        "@context": [
            VC_CONTEXT,
            "https://ashimst.github.io/ku-vc/contexts/ku-student-fitness-context.json",
            "https://w3id.org/security/suites/ed25519-2020/v1",
        ],
        "issuer": "${_issuer}",
        "type": ["VerifiableCredential", "KUStudentFitnessCredential"],
        "validFrom": "${validFrom}",
        "validUntil": "${valid_until}T23:59:59Z",
        "credentialSubject": {
            "id": "${_holderId}",
            "student_id": "${student_id}",
            "full_name": "${full_name}",
            "school": "${school}",
            "valid_until": "${valid_until}",
            "fitness_for_sports": "${fitness_for_sports}",
        },
    }
    fitness_claims = {
        "student_id": {"display": [{"name": "Student ID", "locale": "en"}, {"name": "विद्यार्थी परिचय नं.", "locale": "ne"}]},
        "full_name": {"display": [{"name": "Full Name", "locale": "en"}, {"name": "पूरा नाम", "locale": "ne"}]},
        "school": {"display": [{"name": "School", "locale": "en"}, {"name": "संकाय", "locale": "ne"}]},
        "valid_until": {"display": [{"name": "Valid Until", "locale": "en"}, {"name": "मान्य मिति", "locale": "ne"}]},
        "fitness_for_sports": {"display": [{"name": "Fitness for Sports", "locale": "en"}, {"name": "खेलकुद योग्यता", "locale": "ne"}]},
    }

    inserts = (
        make_insert(
            "KUStudentIDCredential",
            "KUStudentIDCredential",
            "https://ashimst.github.io/ku-vc/contexts/ku-student-id-context.json",
            id_tpl,
            "ku_student_id_vc_ldp",
            "KU Student ID Credential",
            "केयू विद्यार्थी परिचयपत्र",
            "#003366",
            ["student_id", "full_name", "school", "programme", "enrolment_year", "valid_until", "date_of_birth", "gender"],
            id_claims,
            [{"Student ID": "${student_id}", "Full Name": "${full_name}", "School": "${school}"}],
        )
        + make_insert(
            "KUStudentHealthCredential",
            "KUStudentHealthCredential",
            "https://ashimst.github.io/ku-vc/contexts/ku-student-health-context.json",
            health_tpl,
            "ku_student_health_vc_ldp",
            "KU Student Health Card",
            "केयू विद्यार्थी स्वास्थ्य कार्ड",
            "#0B5345",
            ["student_id", "blood_group", "fitness_for_sports", "allergies", "vaccinations", "last_checkup_date", "issuing_clinic"],
            health_claims,
            [{"Student ID": "${student_id}", "Blood Group": "${blood_group}", "Fitness": "${fitness_for_sports}"}],
        )
        + make_insert(
            "KUStudentFitnessCredential",
            "KUStudentFitnessCredential",
            "https://ashimst.github.io/ku-vc/contexts/ku-student-fitness-context.json",
            fitness_tpl,
            "ku_student_fitness_vc_ldp",
            "KU Student Fitness Credential",
            "केयू विद्यार्थी खेलकुद योग्यता प्रमाणपत्र",
            "#1B4F72",
            ["student_id", "full_name", "school", "valid_until", "fitness_for_sports"],
            fitness_claims,
            [{"Student ID": "${student_id}", "Fitness": "${fitness_for_sports}", "Valid Until": "${valid_until}"}],
        )
    )

    OUT_SQL.write_text(prefix + inserts + "\n" + suffix, encoding="utf-8")
    print("Wrote", OUT_SQL)

    migrate = ["-- Generated by build_certify_sql.py: switch live credential configs to VCDM 2.0", "\\c inji_certify postgres"]
    for key_id, tpl in (
        ("KUStudentIDCredential", id_tpl),
        ("KUStudentHealthCredential", health_tpl),
        ("KUStudentFitnessCredential", fitness_tpl),
    ):
        migrate.append(
            f"UPDATE certify.credential_config SET vc_template = '{b64_template(tpl)}', "
            f"context = '{VC_CONTEXT}', upd_dtimes = NOW() WHERE credential_config_key_id = '{key_id}';"
        )
    MIGRATE_SQL.write_text("\n".join(migrate) + "\n", encoding="utf-8")
    print("Wrote", MIGRATE_SQL)


if __name__ == "__main__":
    main()
