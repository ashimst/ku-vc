#!/usr/bin/env python3
"""
Synthetic Data Generator for Kathmandu University (KU) Verifiable Credentials.
Generates 100 synthetic students and matching synthetic KU Health Clinic records.
SYNTHETIC DATA ONLY - never real student names, IDs, photos, or health data.
Apache 2.0 License
"""

import base64
import csv
import hashlib
import io
import random
from datetime import date, timedelta
from pathlib import Path

from faker import Faker
from PIL import Image, ImageDraw

SEED = 20261127
random.seed(SEED)
fake = Faker()
Faker.seed(SEED)

NEPALI_FIRST_NAMES_MALE = [
    "Aarav", "Aayush", "Abhishek", "Anish", "Ashim", "Bibek", "Bikash", "Bishal",
    "Dipesh", "Gaurav", "Kiran", "Manish", "Nabin", "Niraj", "Prakash", "Prashant",
    "Rabin", "Rajesh", "Ramesh", "Rohan", "Sagar", "Sandesh", "Sanjay", "Santosh",
    "Saugat", "Subash", "Suman", "Sunil", "Suresh", "Utsav"
]

NEPALI_FIRST_NAMES_FEMALE = [
    "Aakriti", "Aarati", "Anjali", "Anusha", "Asmita", "Binita", "Bipana", "Deepa",
    "Diksha", "Garima", "Kabita", "Karuna", "Kriti", "Manisha", "Nisha", "Pooja",
    "Prakriti", "Prativa", "Priya", "Puja", "Rakshya", "Rashmi", "Ritu", "Sabina",
    "Samikshya", "Srijana", "Subekshya", "Sujata", "Sunita", "Swastika"
]

NEPALI_SURNAMES = [
    "Adhikari", "Acharya", "Basnet", "Bhandari", "Bhattarai", "Bista", "Chhetri",
    "Dahal", "Devkota", "Ghimire", "Gurung", "Joshi", "Karki", "KC", "Khadka",
    "Koirala", "Lama", "Magar", "Maharjan", "Neupane", "Pandey", "Pant", "Paudel",
    "Pokhrel", "Poudel", "Rai", "Rana", "Regmi", "Shrestha", "Silwal", "Subedi",
    "Tamang", "Thapa", "Tuladhar"
]

SCHOOLS_AND_PROGRAMMES = {
    "School of Science": ("SOS", ["BSc Computer Science", "BSc Biotechnology", "BSc Environmental Science", "BSc Applied Physics"]),
    "School of Engineering": ("SOE", ["BE Computer Engineering", "BE Civil Engineering", "BE Mechanical Engineering", "BE Electrical & Electronics"]),
    "School of Management": ("SOM", ["BBA", "BBIS", "MBA", "BHM"]),
    "School of Medical Sciences": ("SOMED", ["MBBS", "BSc Nursing", "BPT", "BDS"]),
    "School of Education": ("SOED", ["BEd Mathematics", "MEd English", "MEd Educational Leadership"]),
    "School of Arts": ("SOA", ["BA Economics", "BA Media Studies", "BFA Studio Art", "BA Community Development"]),
    "School of Law": ("SOL", ["BBM LLB", "LLM"]),
}

BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
ALLERGIES_POOL = ["None", "Penicillin", "Dust mites", "Peanuts", "Sulfa drugs", "Pollen"]


def generate_avatar_data_uri(student_id: str, initials: str) -> str:
    """Generate a deterministic synthetic geometric avatar PNG as a base64 data URI."""
    digest = hashlib.sha256(student_id.encode("utf-8")).digest()
    bg = (40 + digest[0] % 140, 40 + digest[1] % 140, 40 + digest[2] % 140)
    fg = (240, 240, 245)

    img = Image.new("RGB", (96, 96), bg)
    draw = ImageDraw.Draw(img)
    draw.ellipse([16, 16, 80, 80], outline=fg, width=3)
    draw.rectangle([32, 36, 64, 60], outline=fg, width=2)
    draw.text((38, 42), initials[:2].upper(), fill=fg)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def generate_students(count: int = 100):
    students = []
    health_cards = []
    school_names = list(SCHOOLS_AND_PROGRAMMES.keys())
    today = date(2026, 11, 27)

    for idx in range(1, count + 1):
        gender = "Female" if idx % 2 == 0 else "Male"
        first = random.choice(NEPALI_FIRST_NAMES_FEMALE if gender == "Female" else NEPALI_FIRST_NAMES_MALE)
        last = random.choice(NEPALI_SURNAMES)
        full_name = f"{first} {last}"
        initials = f"{first[0]}{last[0]}"

        school = school_names[(idx - 1) % len(school_names)]
        school_code, programmes = SCHOOLS_AND_PROGRAMMES[school]
        programme = random.choice(programmes)

        # Edge cases:
        # - idx 1..5: expired student IDs (valid_until in 2024)
        # - idx 6..10: unfit for sports
        # - idx 11..15: missing optional fields (allergies='', vaccinations='')
        if idx <= 5:
            enrolment_year = 2020
            valid_until = date(2024, 12, 31).isoformat()
        else:
            enrolment_year = random.choice([2022, 2023, 2024, 2025, 2026])
            valid_until = date(enrolment_year + 4, 8, 31).isoformat()

        student_id = f"KU-{enrolment_year}-{school_code}-{idx:04d}"
        dob = (today - timedelta(days=random.randint(18 * 365, 26 * 365))).isoformat()
        photo = generate_avatar_data_uri(student_id, initials)

        students.append({
            "student_id": student_id,
            "full_name": full_name,
            "date_of_birth": dob,
            "gender": gender,
            "school": school,
            "programme": programme,
            "enrolment_year": str(enrolment_year),
            "valid_until": valid_until,
            "photo": photo,
        })

        blood_group = random.choice(BLOOD_GROUPS)
        if 11 <= idx <= 15:
            allergies = ""
            vaccinations = ""
        else:
            allergies = random.choice(ALLERGIES_POOL)
            hb_date = (today - timedelta(days=random.randint(200, 900))).isoformat()
            td_date = (today - timedelta(days=random.randint(100, 800))).isoformat()
            cov_date = (today - timedelta(days=random.randint(150, 700))).isoformat()
            vaccinations = f"Hepatitis B ({hb_date}); Td ({td_date}); COVID-19 ({cov_date})"

        fitness = "unfit" if 6 <= idx <= 10 else "fit"
        last_checkup = (today - timedelta(days=random.randint(10, 360))).isoformat()

        health_cards.append({
            "student_id": student_id,
            "blood_group": blood_group,
            "allergies": allergies,
            "vaccinations": vaccinations,
            "fitness_for_sports": fitness,
            "last_checkup_date": last_checkup,
            "issuing_clinic": "KU Health Clinic (synthetic)",
        })

    return students, health_cards


def main():
    out_dir = Path(__file__).resolve().parent / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    students, health_cards = generate_students(100)

    student_fields = [
        "student_id", "full_name", "date_of_birth", "gender",
        "school", "programme", "enrolment_year", "valid_until", "photo"
    ]
    with open(out_dir / "ku_students.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=student_fields)
        w.writeheader()
        w.writerows(students)

    health_fields = [
        "student_id", "blood_group", "allergies", "vaccinations",
        "fitness_for_sports", "last_checkup_date", "issuing_clinic"
    ]
    with open(out_dir / "ku_health_cards.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=health_fields)
        w.writeheader()
        w.writerows(health_cards)

    combined_fields = student_fields + [f for f in health_fields if f != "student_id"]
    with open(out_dir / "ku_combined.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=combined_fields)
        w.writeheader()
        for s, h in zip(students, health_cards):
            w.writerow({**s, **h})

    print(f"Generated {len(students)} synthetic students and {len(health_cards)} health cards in {out_dir}")
    print("Expired edge case:", students[0]["student_id"], "|", students[0]["full_name"], "| valid_until:", students[0]["valid_until"])
    print("Unfit edge case:", health_cards[5]["student_id"], "| fitness:", health_cards[5]["fitness_for_sports"])
    print("Missing optional edge case:", health_cards[10]["student_id"], "| allergies:", repr(health_cards[10]["allergies"]))
    print("Active student sample:", students[15]["student_id"], "|", students[15]["full_name"], "| valid_until:", students[15]["valid_until"])


if __name__ == "__main__":
    main()
