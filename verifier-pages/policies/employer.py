"""Internship Employer: enrolment status + fitness only.

ldp_vc (Ed25519Signature2020) has no cryptographic selective disclosure, so instead of
showing the employer a filtered health card, KU issues a separate, minimal
KUStudentFitnessCredential that contains nothing medical beyond fit/unfit.
"""
from . import VerifierPolicy

POLICY = VerifierPolicy(
    id="employer",
    title_en="Internship Employer",
    title_ne="इन्टर्नसिप रोजगारदाता",
    purpose_en="Confirm enrolment and fitness-for-work status — no medical details.",
    purpose_ne="भर्ना तथा कामका लागि योग्यता मात्र पुष्टि गर्ने — कुनै स्वास्थ्य विवरण बिना।",
    accepts=("KUStudentFitnessCredential",),
    disclose={"KUStudentFitnessCredential": ("full_name", "school", "valid_until", "fitness_for_sports")},
    rule_descriptions=(("Fitness credential must be valid, unexpired and not revoked",
                        "योग्यता प्रमाणपत्र मान्य, म्याद ननाघेको र रद्द नगरिएको हुनुपर्छ"),),
    accent="#7a4b00",
    order=30,
)
