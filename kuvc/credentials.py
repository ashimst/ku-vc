"""Registry of KU credential types and bilingual (English / Nepali) claim labels.

The Inji Certify side of each type (Velocity template, JSON-LD context, SQL query)
is configured in infra/; this module is the Python-side mirror used by the apps.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class CredentialType:
    config_id: str          # credential_configuration_id in Inji Certify
    scope: str              # OAuth scope -> SQL query in certify-postgres-ku.properties
    short: str              # short CLI / URL name
    label_en: str
    label_ne: str
    color: str
    claims: tuple = field(default_factory=tuple)


CLAIM_LABELS: dict[str, tuple[str, str]] = {
    "student_id": ("Student ID", "विद्यार्थी परिचय नं."),
    "full_name": ("Full Name", "पूरा नाम"),
    "date_of_birth": ("Date of Birth", "जन्म मिति"),
    "gender": ("Gender", "लिङ्ग"),
    "school": ("School", "संकाय"),
    "programme": ("Programme", "कार्यक्रम"),
    "enrolment_year": ("Enrolment Year", "भर्ना वर्ष"),
    "valid_until": ("Valid Until", "मान्य मिति"),
    "photo": ("Photo", "फोटो"),
    "blood_group": ("Blood Group", "रक्त समूह"),
    "allergies": ("Allergies", "एलर्जी"),
    "vaccinations": ("Vaccinations", "खोप विवरण"),
    "fitness_for_sports": ("Fitness for Sports", "खेलकुद योग्यता"),
    "last_checkup_date": ("Last Check-up", "पछिल्लो जाँच मिति"),
    "issuing_clinic": ("Issuing Clinic", "जारी गर्ने क्लिनिक"),
}

STUDENT_ID = CredentialType(
    "KUStudentIDCredential", "ku_student_id_vc_ldp", "id",
    "Student ID Card", "विद्यार्थी परिचयपत्र", "#0b3d6e",
    ("student_id", "full_name", "date_of_birth", "gender", "school", "programme",
     "enrolment_year", "valid_until", "photo"),
)
HEALTH = CredentialType(
    "KUStudentHealthCredential", "ku_student_health_vc_ldp", "health",
    "Health Card", "स्वास्थ्य कार्ड", "#0b5345",
    ("student_id", "blood_group", "allergies", "vaccinations", "fitness_for_sports",
     "last_checkup_date", "issuing_clinic"),
)
FITNESS = CredentialType(
    "KUStudentFitnessCredential", "ku_student_fitness_vc_ldp", "fitness",
    "Fitness Credential", "खेलकुद योग्यता प्रमाणपत्र", "#7a4b00",
    ("student_id", "full_name", "school", "valid_until", "fitness_for_sports"),
)

CREDENTIAL_TYPES: dict[str, CredentialType] = {
    c.config_id: c for c in (STUDENT_ID, HEALTH, FITNESS)
}


def get_type(name: str) -> CredentialType:
    """Look up a type by config_id ('KUStudentIDCredential') or short name ('id')."""
    if name in CREDENTIAL_TYPES:
        return CREDENTIAL_TYPES[name]
    for c in CREDENTIAL_TYPES.values():
        if c.short == name:
            return c
    raise KeyError(f"Unknown credential type: {name!r} (use one of: id, health, fitness)")


def type_of(vc: dict) -> CredentialType | None:
    """Return the KU credential type of a VC, or None if it is not a KU credential."""
    for t in vc.get("type", []):
        if t in CREDENTIAL_TYPES:
            return CREDENTIAL_TYPES[t]
    return None


def label(claim: str, lang: str = "en") -> str:
    en, ne = CLAIM_LABELS.get(claim, (claim.replace("_", " ").title(),) * 2)
    return ne if lang == "ne" else en
