"""Custom command to seed Knowvia admin credentials and CBSE Class 10 Science data."""

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from apps.accounts.models import StudentRemark, TeacherClassAssignment, TeacherProfile, UserProfile
from apps.learning.models import (
    Chapter,
    DoubtLog,
    Institute,
    PlatformSetting,
    RecordedClass,
    SchoolClass,
    StudentProgress,
    Subject,
    Topic,
)


class Command(BaseCommand):
    """Idempotently seeds PostgreSQL with the Knowvia admin user and starter workflow data."""

    help = "Create the default Knowvia admin account (knowvia / 12345678) and sample learning data."

    def handle(self, *args, **options):
        """Run all seeding helpers in order without duplicating existing records."""
        institute = self._seed_institutes()
        admin_user = self._seed_admin_user(institute)
        users = self._seed_sample_users(institute)
        subject, chapters = self._seed_curriculum()
        self._seed_recorded_classes(institute, chapters, users["teacher"])
        self._seed_doubts(chapters, users["students"])
        self._seed_classes_and_progress(institute, subject, chapters, users["teacher"], users["students"])
        self._seed_platform_settings()

        self.stdout.write(
            self.style.SUCCESS(
                f"Knowvia database seeded! Admin user: '{admin_user.username}' | Subject: '{subject}'"
            )
        )

    def _seed_institutes(self) -> Institute:
        """Create starter institutes matching the Knowvia academic deployment workflow."""
        primary_institute, _ = Institute.objects.get_or_create(
            code="KVA-KOCHI-01",
            defaults={
                "name": "Knowvia Model Academy",
                "city": "Kochi",
                "board": "CBSE",
                "is_active": True,
            },
        )
        Institute.objects.get_or_create(
            code="KVA-TVM-02",
            defaults={
                "name": "Sahyadri Public School",
                "city": "Thiruvananthapuram",
                "board": "CBSE",
                "is_active": True,
            },
        )
        return primary_institute

    def _seed_admin_user(self, institute: Institute) -> User:
        """Create or update the Platform Admin account using .env credentials."""
        username = settings.KNOWVIA_ADMIN_USERNAME
        password = settings.KNOWVIA_ADMIN_PASSWORD
        email = settings.KNOWVIA_ADMIN_EMAIL

        admin_user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": email,
                "first_name": "Knowvia",
                "last_name": "Admin",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        admin_user.is_staff = True
        admin_user.is_superuser = True
        admin_user.email = email
        admin_user.set_password(password)
        admin_user.save()

        UserProfile.objects.update_or_create(
            user=admin_user,
            defaults={
                "role": UserProfile.Role.PLATFORM_ADMIN,
                "institute": institute,
                "learning_level": UserProfile.LearningLevel.ADVANCED,
                "is_google_linked": True,
            },
        )
        action = "Created" if created else "Updated"
        self.stdout.write(f"{action} Platform Admin account: {username}")
        return admin_user

    def _seed_sample_users(self, institute: Institute) -> dict:
        """Create sample teacher, institute admin, parent, and student accounts."""
        def upsert_user(username, first, last, email, role, level, is_staff=False):
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": first,
                    "last_name": last,
                    "email": email,
                    "is_staff": is_staff,
                },
            )
            if created or not user.password or not user.has_usable_password():
                user.set_password("KnowviaDemo@2026")
                user.save()
            UserProfile.objects.get_or_create(
                user=user,
                defaults={
                    "role": role,
                    "institute": institute,
                    "learning_level": level,
                    "is_google_linked": True,
                },
            )
            return user

        teacher = upsert_user(
            "teacher_meera", "Meera", "Nair", "meera@knowvia.local",
            UserProfile.Role.TEACHER, UserProfile.LearningLevel.ADVANCED,
        )
        upsert_user(
            "inst_admin_arjun", "Arjun", "Menon", "arjun@knowvia.local",
            UserProfile.Role.INSTITUTE_ADMIN, UserProfile.LearningLevel.ADVANCED,
        )
        upsert_user(
            "parent_kavya", "Kavya", "Pillai", "kavya@knowvia.local",
            UserProfile.Role.PARENT, UserProfile.LearningLevel.INTERMEDIATE,
        )
        student_1 = upsert_user(
            "student_ananya", "Ananya", "Raj", "ananya@knowvia.local",
            UserProfile.Role.STUDENT, UserProfile.LearningLevel.BEGINNER,
        )
        student_2 = upsert_user(
            "student_rohan", "Rohan", "Varma", "rohan@knowvia.local",
            UserProfile.Role.STUDENT, UserProfile.LearningLevel.INTERMEDIATE,
        )
        student_3 = upsert_user(
            "student_diya", "Diya", "Mathew", "diya@knowvia.local",
            UserProfile.Role.STUDENT, UserProfile.LearningLevel.ADVANCED,
        )
        return {"teacher": teacher, "students": [student_1, student_2, student_3]}

    def _seed_curriculum(self) -> tuple[Subject, dict]:
        """Seed CBSE Class 10 Science chapters and starter curated topics."""
        subject, _ = Subject.objects.get_or_create(
            name="Science",
            board="CBSE",
            grade_level="Class 10",
            defaults={
                "description": "Initial Knowvia scope covering Physics, Chemistry, and Biology concepts for CBSE Class 10.",
            },
        )

        chapter_specs = [
            (1, "Chemical Reactions and Equations", "Balancing equations, types of reactions, oxidation and reduction.", False, [
                ("Balanced Chemical Equations", "LHS and RHS atom counts remain equal to satisfy conservation of mass.", "2H2 + O2 -> 2H2O"),
            ]),
            (6, "Life Processes", "Nutrition, respiration, transportation, and excretion in living organisms.", False, [
                ("Photosynthesis", "Autotrophs convert light energy, CO2, and water into glucose and oxygen.", "6CO2 + 6H2O -> C6H12O6 + 6O2"),
            ]),
            (9, "Light - Reflection and Refraction", "Spherical mirrors, lenses, ray diagrams, and refractive index.", False, [
                ("Mirror Formula", "Relates object distance (u), image distance (v), and focal length (f).", "1/f = 1/v + 1/u"),
            ]),
            (11, "Electricity", "Electric current, potential difference, Ohm's Law, resistance, and power.", True, [
                ("Ohm's Law", "At constant temperature, current through a conductor is directly proportional to voltage.", "V = I x R"),
                ("Electric Power", "Rate at which electrical energy is consumed in a circuit.", "P = V x I"),
            ]),
            (12, "Magnetic Effects of Electric Current", "Magnetic fields, right-hand thumb rule, solenoids, and electric safety.", False, [
                ("Right-Hand Thumb Rule", "Thumb points along current direction while curled fingers show magnetic field lines.", "B proportional to I / r"),
            ]),
        ]

        chapters = {}
        for number, title, summary, is_demo, topics in chapter_specs:
            chapter, _ = Chapter.objects.get_or_create(
                subject=subject,
                number=number,
                defaults={
                    "title": title,
                    "summary": summary,
                    "is_core_demo": is_demo,
                },
            )
            for idx, (t_title, notes, formula) in enumerate(topics, start=1):
                Topic.objects.get_or_create(
                    chapter=chapter,
                    title=t_title,
                    defaults={
                        "curated_notes": notes,
                        "key_formula": formula,
                        "order": idx,
                    },
                )
            chapters[number] = chapter

        return subject, chapters

    def _seed_recorded_classes(self, institute: Institute, chapters: dict, teacher: User):
        """Seed teacher-uploaded recorded classes across published and pending states."""
        specs = [
            (chapters[11], "Understanding Ohm's Law with Live Circuit Visuals", "Core demonstration lesson animating V = I x R step by step.", 28, 3, RecordedClass.Status.PUBLISHED),
            (chapters[9], "Concave vs Convex Mirror Ray Diagrams", "Covers focus, pole, centre of curvature, and image formation.", 35, 2, RecordedClass.Status.PUBLISHED),
            (chapters[1], "Balancing Chemical Equations Made Easy", "Visual atom-counting method for CBSE board exam prep.", 24, 2, RecordedClass.Status.PENDING),
            (chapters[6], "Human Heart & Double Circulation Explained", "Animated pathway tracing oxygenated and deoxygenated blood.", 31, 4, RecordedClass.Status.PUBLISHED),
            (chapters[12], "Magnetic Field Lines Around a Solenoid", "Compares a solenoid's magnetic field to a bar magnet.", 22, 1, RecordedClass.Status.DRAFT),
        ]
        for chapter, title, desc, mins, checkpoints, status in specs:
            RecordedClass.objects.get_or_create(
                title=title,
                defaults={
                    "institute": institute,
                    "chapter": chapter,
                    "teacher": teacher,
                    "description": desc,
                    "video_url": "https://www.youtube.com/watch?v=example",
                    "duration_minutes": mins,
                    "checkpoint_count": checkpoints,
                    "status": status,
                },
            )

    def _seed_doubts(self, chapters: dict, students: list[User]):
        """Seed sample student doubts across text, voice, photo, and YouTube modes."""
        specs = [
            (students[0], chapters[11], "Explain Ohm's Law with a simple everyday example.", DoubtLog.InputMode.TEXT, DoubtLog.Level.BEGINNER, "Water flow analogy: voltage is pressure, current is flow rate, resistance is narrow pipe."),
            (students[1], chapters[11], "If V = 12V and R = 4 ohm, how do I find current I?", DoubtLog.InputMode.VOICE, DoubtLog.Level.INTERMEDIATE, "Using I = V / R = 12 / 4 = 3 A with step-by-step substitution."),
            (students[2], chapters[9], "Why does a pencil look bent when dipped in water?", DoubtLog.InputMode.PHOTO, DoubtLog.Level.ADVANCED, "Refraction bends light rays away from the normal when moving from water to air."),
            (students[1], chapters[1], "How do I balance Fe + H2O -> Fe3O4 + H2?", DoubtLog.InputMode.YOUTUBE, DoubtLog.Level.INTERMEDIATE, "3Fe + 4H2O -> Fe3O4 + 4H2 verified by atom counts on both sides."),
            (students[0], chapters[6], "Why are arteries thicker than veins?", DoubtLog.InputMode.TEXT, DoubtLog.Level.BEGINNER, "Arteries carry blood under high pressure away from the heart."),
        ]
        for student, chapter, question, mode, level, summary in specs:
            DoubtLog.objects.get_or_create(
                question_text=question,
                defaults={
                    "student": student,
                    "chapter": chapter,
                    "input_mode": mode,
                    "explanation_level": level,
                    "ai_summary": summary,
                    "is_resolved": True,
                },
            )

    def _seed_classes_and_progress(
        self,
        institute: Institute,
        subject: Subject,
        chapters: dict,
        teacher: User,
        students: list[User],
    ):
        """Seed sample academic classes, teacher subject assignments, and student progress rows."""
        school_class, _ = SchoolClass.objects.get_or_create(
            name="CBSE 10 Science Batch",
            grade_level="Class 10",
            section="A",
            defaults={
                "institute": institute,
                "class_teacher": teacher,
                "is_active": True,
            },
        )
        school_class.subjects.add(subject)

        # Assign the seeded teacher to Science and create full TeacherProfile, assignment, and remarks.
        teacher_profile = UserProfile.objects.filter(user=teacher).first()
        if teacher_profile:
            teacher_profile.assigned_subjects.add(subject)

        tp, _ = TeacherProfile.objects.get_or_create(
            user=teacher,
            defaults={
                "full_name": teacher.get_full_name().strip() or teacher.username,
                "mobile": "9847012345",
                "qualification": "M.Sc. Physics, B.Ed.",
                "specialization": "CBSE Class 10 Science",
                "experience_years": 7,
                "profile_photo": "",
            },
        )
        TeacherClassAssignment.objects.get_or_create(
            teacher=tp,
            school_class=school_class,
            subject=subject,
        )

        progress_specs = [
            (students[0], chapters[11], 72, 2, 3, 78),
            (students[1], chapters[11], 88, 3, 2, 90),
            (students[2], chapters[9], 95, 4, 1, 94),
            (students[0], chapters[6], 54, 1, 2, 68),
            (students[1], chapters[1], 65, 2, 1, 75),
        ]
        for student in students:
            profile = UserProfile.objects.filter(user=student).first()
            if profile and profile.school_class_id is None:
                profile.school_class = school_class
                profile.save(update_fields=["school_class"])

        # Seed starter teacher remarks for students.
        remark_specs = [
            (students[0], "Good curiosity during Electricity doubts. Practice Ohm's Law numericals daily."),
            (students[1], "Strong grasp of circuit formulas and ray diagrams. Keep up the great consistency."),
            (students[2], "Excellent quiz performance in Light reflection and refraction concepts."),
        ]
        for student, text in remark_specs:
            st_profile = UserProfile.objects.filter(user=student).first()
            if st_profile:
                StudentRemark.objects.get_or_create(
                    teacher=tp,
                    student=st_profile,
                    remark_text=text,
                )

        for student, chapter, pct, vids, doubts, score in progress_specs:
            StudentProgress.objects.get_or_create(
                student=student,
                chapter=chapter,
                defaults={
                    "completion_percent": pct,
                    "videos_watched": vids,
                    "doubts_asked": doubts,
                    "quiz_score": score,
                },
            )

    def _seed_platform_settings(self):
        """Create editable platform settings displayed inside the Admin Dashboard."""
        defaults = [
            ("active_scope", "CBSE Class 10 Science", "Initial curriculum scope enabled for learners."),
            ("ai_engine_status", "Ready (Prototype Mode)", "Structured lesson generator and Ohm's Law demo."),
            ("default_explanation_level", "intermediate", "Fallback level before adaptive assessment."),
            ("youtube_extension_enabled", "true", "Allow companion doubts with transcript fallbacks."),
            ("checkpoints_enabled", "true", "Enable pause-and-quiz checkpoints in recorded classes."),
        ]
        for key, value, desc in defaults:
            PlatformSetting.objects.get_or_create(
                key=key,
                defaults={"value": value, "description": desc},
            )
