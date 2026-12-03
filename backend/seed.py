"""Seed 40 SYNTHETIC students in A-204 (5 rows x 8 cols), a teacher, an auditor.
Usage (PowerShell):  python -m backend.seed "DemoPassw0rdHere"
All data is fictional.
"""
import sys
from pathlib import Path

from sqlalchemy import delete, insert, select, update

try:
    from .app.core.config import get_settings
    from .app.database.schema import (
        make_engine,
        metadata,
        users,
        classrooms,
        students,
        seating_assignments,
        teacher_classrooms,
    )
    from .app.security.auth import hash_password, validate_password_strength
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from backend.app.core.config import get_settings
    from backend.app.database.schema import (
        make_engine,
        metadata,
        users,
        classrooms,
        students,
        seating_assignments,
        teacher_classrooms,
    )
    from backend.app.security.auth import hash_password, validate_password_strength

FIRST = ["Aarav", "Diya", "Kabir", "Meera", "Rohan", "Isha", "Vihaan", "Anaya"]
LAST = ["Verma", "Nair", "Gill", "Rao", "Das"]
DEPT = ["Computer Science", "Electronics", "Mechanical", "Civil"]


def main(pw: str):
    if not pw:
        raise ValueError("Password is required.")
    validate_password_strength(pw)
    eng = make_engine(get_settings().database_url)
    metadata.create_all(eng)
    h = hash_password(pw)
    with eng.begin() as c:
        classroom_row = c.execute(
            select(classrooms.c.id).where(classrooms.c.code == "A-204")
        ).first()
        if classroom_row:
            cid = classroom_row[0]
            c.execute(
                update(classrooms)
                .where(classrooms.c.id == cid)
                .values(n_rows=5, n_cols=8)
            )
        else:
            cid = c.execute(
                insert(classrooms).values(code="A-204", n_rows=5, n_cols=8)
            ).inserted_primary_key[0]

        c.execute(delete(seating_assignments).where(seating_assignments.c.classroom_id == cid))

        for i in range(40):
            email = f"student{i+1:02d}@demo.example"
            user_row = c.execute(select(users.c.id).where(users.c.email == email)).first()
            if user_row:
                uid = user_row[0]
                c.execute(
                    update(users)
                    .where(users.c.id == uid)
                    .values(password_hash=h, role="student")
                )
            else:
                uid = c.execute(
                    insert(users).values(email=email, password_hash=h, role="student")
                ).inserted_primary_key[0]

            student_code = f"STU{1000+i}"
            full_name = f"{FIRST[i % 8]} {LAST[i // 8]}"
            department = DEPT[i % 4]
            student_row = c.execute(select(students.c.id).where(students.c.user_id == uid)).first()
            if student_row:
                sid = student_row[0]
                c.execute(
                    update(students)
                    .where(students.c.id == sid)
                    .values(student_code=student_code, full_name=full_name, department=department)
                )
            else:
                sid = c.execute(
                    insert(students).values(
                        user_id=uid,
                        student_code=student_code,
                        full_name=full_name,
                        department=department,
                    )
                ).inserted_primary_key[0]

            c.execute(insert(seating_assignments).values(classroom_id=cid, student_id=sid, seat_row=i // 8 + 1, seat_col=i % 8 + 1))

        teacher_row = c.execute(select(users.c.id).where(users.c.email == "teacher@demo.example")).first()
        if teacher_row:
            t = teacher_row[0]
            c.execute(update(users).where(users.c.id == t).values(password_hash=h, role="teacher"))
        else:
            t = c.execute(
                insert(users).values(email="teacher@demo.example", password_hash=h, role="teacher")
            ).inserted_primary_key[0]
        c.execute(delete(teacher_classrooms).where(teacher_classrooms.c.classroom_id == cid))
        c.execute(insert(teacher_classrooms).values(teacher_user_id=t, classroom_id=cid))

        auditor_row = c.execute(select(users.c.id).where(users.c.email == "auditor@demo.example")).first()
        if auditor_row:
            c.execute(
                update(users)
                .where(users.c.id == auditor_row[0])
                .values(password_hash=h, role="auditor")
            )
        else:
            c.execute(insert(users).values(email="auditor@demo.example", password_hash=h, role="auditor"))
    print("Seeded 40 students, 1 teacher, 1 auditor (demo logins: student01..40@demo.example, teacher@demo.example).")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python -m backend.seed "ChooseADemoPassw0rd"')
    main(sys.argv[1])
