"""EXTENSION EXAMPLE — Inter-School Sports Meet registration desk.

This whole verifier was added by writing this one file (~25 lines of Python):
no change to Inji, the database, the templates or the app. It shows the three
extension points of a VerifierPolicy:

  1. accepts   — two credential types are acceptable (fitness OR full health card)
  2. disclose  — the desk sees only the claims it needs
  3. rules     — a business rule on top of cryptographic verification:
                 the student must be marked fit for sports.

Try it: verify the Fitness credential of KU-2023-SOA-0006 (synthetic "unfit"
student) here -> the signature is valid but the policy rejects it.
"""
from . import VerifierPolicy, require_claim_equals

POLICY = VerifierPolicy(
    id="sports-meet",
    title_en="Inter-School Sports Meet",
    title_ne="अन्तर-विद्यालय खेलकुद प्रतियोगिता",
    purpose_en="Register only students who are certified fit for sports.",
    purpose_ne="खेलकुदका लागि योग्य प्रमाणित विद्यार्थी मात्र दर्ता गर्ने।",
    accepts=("KUStudentFitnessCredential", "KUStudentHealthCredential"),
    disclose={
        "KUStudentFitnessCredential": ("full_name", "school", "fitness_for_sports"),
        "KUStudentHealthCredential": ("student_id", "fitness_for_sports", "last_checkup_date"),
    },
    rules=(require_claim_equals("fitness_for_sports", "fit",
                                "Student is not certified fit for sports",
                                "विद्यार्थी खेलकुदका लागि योग्य प्रमाणित छैनन्"),),
    rule_descriptions=(("Credential must be valid, unexpired and not revoked",
                        "प्रमाणपत्र मान्य, म्याद ननाघेको र रद्द नगरिएको हुनुपर्छ"),
                       ("fitness_for_sports must be \"fit\"", "खेलकुद योग्यता \"fit\" हुनुपर्छ")),
    accent="#8e2c48",
    order=90,
    is_extension_example=True,
)
