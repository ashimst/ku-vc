#!/usr/bin/env bash
# Creates (if needed) and (re)loads certify.ku_students / certify.ku_health_cards
# from the synthetic CSVs in data-generator/output. SYNTHETIC DATA ONLY.
# Usage: ./seed_ku_tables.sh            # truncate + reload all students
# Apache 2.0 License.
set -euo pipefail
cd "$(dirname "$0")"
OUT=../data-generator/output
PSQL=(docker exec -i ku-postgres psql -v ON_ERROR_STOP=1 -U postgres)

"${PSQL[@]}" -d postgres < config/ku_tables.sql

"${PSQL[@]}" -d inji_certify -c "TRUNCATE certify.ku_issued_credentials, certify.ku_health_cards, certify.ku_students;"

# FORCE_NOT_NULL turns empty CSV cells into '' rather than NULL (see ku_tables.sql).
"${PSQL[@]}" -d inji_certify -c "\copy certify.ku_students (student_id,full_name,date_of_birth,gender,school,programme,enrolment_year,valid_until,photo) FROM STDIN WITH (FORMAT csv, HEADER true, FORCE_NOT_NULL (photo))" < "$OUT/ku_students.csv"
"${PSQL[@]}" -d inji_certify -c "\copy certify.ku_health_cards (student_id,blood_group,allergies,vaccinations,fitness_for_sports,last_checkup_date,issuing_clinic) FROM STDIN WITH (FORMAT csv, HEADER true, FORCE_NOT_NULL (blood_group,allergies,vaccinations,issuing_clinic))" < "$OUT/ku_health_cards.csv"

"${PSQL[@]}" -d inji_certify -c "SELECT (SELECT count(*) FROM certify.ku_students) AS students, (SELECT count(*) FROM certify.ku_health_cards) AS health_cards;"
