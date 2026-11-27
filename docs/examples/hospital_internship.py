"""LIVE-DEMO EXTENSION — Dhulikhel Hospital clinical internship desk.

Copy this file into verifier-pages/policies/ and restart the verifier container:

    cp docs/examples/hospital_internship.py verifier-pages/policies/
    docker restart ku-verifier-pages

A new verifier appears at http://localhost:8502/verify/hospital-internship with
a *custom* Python rule: only School of Medical Sciences students are accepted.
"""
from . import VerifierPolicy


def must_be_medical_student(subject: dict):
    """Custom rule: any Python is allowed here — return None to pass, (en, ne) to fail."""
    if subject.get("school") == "School of Medical Sciences":
        return None
    return ("Only School of Medical Sciences students may join clinical rotations",
            "चिकित्सा विज्ञान संकायका विद्यार्थी मात्र क्लिनिकल रोटेसनमा सहभागी हुन सक्छन्")


POLICY = VerifierPolicy(
    id="hospital-internship",
    title_en="Dhulikhel Hospital — Clinical Internship",
    title_ne="धुलिखेल अस्पताल — क्लिनिकल इन्टर्नसिप",
    purpose_en="Admit medical students to clinical rotations.",
    purpose_ne="चिकित्सा विद्यार्थीलाई क्लिनिकल रोटेसनमा भर्ना गर्ने।",
    accepts=("KUStudentIDCredential",),
    disclose={"KUStudentIDCredential": ("photo", "full_name", "school", "programme", "valid_until")},
    rules=(must_be_medical_student,),
    rule_descriptions=(("Student ID must be valid, unexpired and not revoked",
                        "विद्यार्थी परिचयपत्र मान्य, म्याद ननाघेको र रद्द नगरिएको हुनुपर्छ"),
                       ("Must be enrolled in the School of Medical Sciences",
                        "चिकित्सा विज्ञान संकायमा भर्ना भएको हुनुपर्छ")),
    accent="#1f6f8b",
    order=95,
    is_extension_example=True,
)
