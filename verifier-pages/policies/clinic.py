"""Campus Clinic / Dhulikhel Hospital: the full synthetic health card, for treatment.

From a wallet it asks for two credentials at once: student ID (photo, name) + health card."""
from . import VerifierPolicy

POLICY = VerifierPolicy(
    id="clinic",
    title_en="Campus Clinic / Dhulikhel Hospital",
    title_ne="क्याम्पस क्लिनिक / धुलिखेल अस्पताल",
    purpose_en="Read the student's health card (blood group, allergies, vaccinations) for care.",
    purpose_ne="उपचारका लागि विद्यार्थीको स्वास्थ्य कार्ड (रक्त समूह, एलर्जी, खोप) हेर्ने।",
    accepts=("KUStudentHealthCredential",),
    disclose={"KUStudentHealthCredential": ("student_id", "blood_group", "allergies", "vaccinations",
                                            "fitness_for_sports", "last_checkup_date", "issuing_clinic"),
              "KUStudentIDCredential": ("photo", "full_name")},
    # Wallet request: the health card AND the student ID in one presentation, so the clinic can match
    # the photo to the patient. Both must be bound to the same device key (holder binding).
    presentation=(("KUStudentIDCredential", "KUStudentHealthCredential"),),
    rule_descriptions=(("Health card must be valid, unexpired and not revoked",
                        "स्वास्थ्य कार्ड मान्य, म्याद ननाघेको र रद्द नगरिएको हुनुपर्छ"),),
    accent="#0b5345",
    order=20,
)
