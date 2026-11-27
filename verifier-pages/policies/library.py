"""Library / Exam Hall: is this person a currently enrolled KU student?
Sees only name, photo and school — no date of birth, gender, programme or health data."""
from . import VerifierPolicy

POLICY = VerifierPolicy(
    id="library",
    title_en="Library & Exam Hall",
    title_ne="पुस्तकालय तथा परीक्षा हल",
    purpose_en="Confirm the holder is an enrolled KU student before entry.",
    purpose_ne="प्रवेश अघि धारक काठमाडौं विश्वविद्यालयका भर्ना भएका विद्यार्थी हुन् भनी पुष्टि गर्ने।",
    accepts=("KUStudentIDCredential",),
    disclose={"KUStudentIDCredential": ("photo", "full_name", "school")},
    rule_descriptions=(("Student ID card must be valid, unexpired and not revoked",
                        "विद्यार्थी परिचयपत्र मान्य, म्याद ननाघेको र रद्द नगरिएको हुनुपर्छ"),),
    accent="#0b3d6e",
    order=10,
)
