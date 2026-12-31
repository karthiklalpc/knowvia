"""DRF serializers for authentication, password reset, Gmail sign-in, and user profiles."""

from django.contrib.auth.models import User
from rest_framework import serializers
from .models import StudentRemark, TeacherClassAssignment, TeacherProfile, UserProfile
from .services import authenticate_with_username_or_email


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializes a Knowvia user profile together with key Django User fields."""

    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)
    is_active = serializers.BooleanField(source="user.is_active", read_only=True)
    full_name = serializers.SerializerMethodField()
    role_label = serializers.CharField(source="get_role_display", read_only=True)
    level_label = serializers.CharField(source="get_learning_level_display", read_only=True)
    institute_name = serializers.CharField(source="institute.name", read_only=True, default=None)
    school_class_name = serializers.CharField(source="school_class.name", read_only=True, default=None)
    assigned_subject_ids = serializers.SerializerMethodField()
    assigned_subject_names = serializers.SerializerMethodField()
    is_admin = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = [
            "id",
            "user",
            "username",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "phone_number",
            "is_active",
            "role",
            "role_label",
            "learning_level",
            "level_label",
            "institute",
            "institute_name",
            "school_class",
            "school_class_name",
            "assigned_subject_ids",
            "assigned_subject_names",
            "is_google_linked",
            "is_admin",
            "created_at",
        ]

    def get_full_name(self, obj: UserProfile) -> str:
        """Return the user's full name, falling back to their username."""
        return obj.user.get_full_name().strip() or obj.user.username

    def get_assigned_subject_ids(self, obj: UserProfile) -> list[int]:
        """Return list of Subject IDs assigned to a teacher."""
        return list(obj.assigned_subjects.values_list("id", flat=True))

    def get_assigned_subject_names(self, obj: UserProfile) -> list[str]:
        """Return list of readable Subject names assigned to a teacher."""
        return [str(subj) for subj in obj.assigned_subjects.all()]

    def get_is_admin(self, obj: UserProfile) -> bool:
        """Indicate whether the serialized user holds admin dashboard privileges."""
        return obj.is_admin_role()


class LoginSerializer(serializers.Serializer):
    """Validates username-or-email and password credentials for API login requests."""

    username = serializers.CharField(required=False, allow_blank=True, trim_whitespace=True)
    identifier = serializers.CharField(required=False, allow_blank=True, trim_whitespace=True)
    password = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs: dict) -> dict:
        """Authenticate the supplied username or email address against PostgreSQL."""
        identifier = (attrs.get("identifier") or attrs.get("username") or "").strip()
        password = attrs.get("password", "")
        if not identifier:
            raise serializers.ValidationError("Please enter your username or email address.")

        user = authenticate_with_username_or_email(identifier, password)
        if not user:
            raise serializers.ValidationError("Invalid username/email or password.")
        if not user.is_active:
            raise serializers.ValidationError("This account is currently inactive.")
        attrs["user"] = user
        return attrs


class ForgotPasswordSerializer(serializers.Serializer):
    """Validates a username or email submitted to request a password reset link."""

    identifier = serializers.CharField(required=True, trim_whitespace=True)


class RegisterSerializer(serializers.Serializer):
    """Validates public self-registration for Students, Teachers, and Parents."""

    ALLOWED_PUBLIC_ROLES = [
        UserProfile.Role.STUDENT,
        UserProfile.Role.TEACHER,
        UserProfile.Role.PARENT,
    ]

    full_name = serializers.CharField(max_length=120, required=False, allow_blank=True, trim_whitespace=True)
    username = serializers.CharField(max_length=150, required=True, trim_whitespace=True)
    email = serializers.EmailField(required=True, trim_whitespace=True)
    role = serializers.ChoiceField(
        choices=[(r, r.title()) for r in ALLOWED_PUBLIC_ROLES],
        default=UserProfile.Role.STUDENT,
    )
    learning_level = serializers.ChoiceField(
        choices=UserProfile.LearningLevel.choices,
        default=UserProfile.LearningLevel.BEGINNER,
    )
    password = serializers.CharField(min_length=6, required=True, write_only=True)
    confirm_password = serializers.CharField(min_length=6, required=True, write_only=True)

    def validate_username(self, value: str) -> str:
        """Ensure the chosen username is not already taken."""
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("This username is already taken.")
        return value

    def validate_email(self, value: str) -> str:
        """Ensure the email address is unique across Knowvia accounts."""
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value.lower()

    def validate(self, attrs: dict) -> dict:
        """Verify both password fields match before creating the PostgreSQL user."""
        if attrs.get("password") != attrs.get("confirm_password"):
            raise serializers.ValidationError("Passwords do not match.")
        return attrs

    def create(self, validated_data: dict) -> User:
        """Create the Django User and linked Knowvia UserProfile inside PostgreSQL."""
        full_name = validated_data.get("full_name", "").strip()
        parts = full_name.split(None, 1)
        first_name = parts[0] if parts else ""
        last_name = parts[1] if len(parts) > 1 else ""

        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=first_name,
            last_name=last_name,
        )
        UserProfile.objects.create(
            user=user,
            role=validated_data.get("role", UserProfile.Role.STUDENT),
            learning_level=validated_data.get("learning_level", UserProfile.LearningLevel.BEGINNER),
        )
        return user


class GoogleAuthSerializer(serializers.Serializer):
    """Validates a Google ID token sent by the web portal or React Native app."""

    id_token = serializers.CharField(required=True, trim_whitespace=True)


def get_or_create_user_profile(user: User) -> UserProfile:
    """Ensure every Django User has an associated Knowvia UserProfile record."""
    default_role = (
        UserProfile.Role.PLATFORM_ADMIN if user.is_superuser else UserProfile.Role.STUDENT
    )
    profile, _ = UserProfile.objects.get_or_create(user=user, defaults={"role": default_role})
    return profile


def get_or_create_teacher_profile(user: User) -> TeacherProfile:
    """Ensure every Teacher (or Admin acting as teacher) has a TeacherProfile record."""
    user_profile = get_or_create_user_profile(user)
    teacher_profile, _ = TeacherProfile.objects.get_or_create(
        user=user,
        defaults={
            "full_name": user.get_full_name().strip() or user.username,
            "mobile": user_profile.phone_number or "",
        },
    )
    return teacher_profile


class TeacherProfileSerializer(serializers.ModelSerializer):
    """Serializes the exact TEACHER PROFILE table fields."""

    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = TeacherProfile
        fields = [
            "teacher_id",
            "user",
            "username",
            "email",
            "full_name",
            "mobile",
            "qualification",
            "specialization",
            "experience_years",
            "profile_photo",
            "created_at",
        ]
        read_only_fields = ["teacher_id", "user", "created_at"]


class TeacherClassAssignmentSerializer(serializers.ModelSerializer):
    """Serializes TEACHER CLASS ASSIGNMENT rows linking teacher, class, and subject."""

    teacher_name = serializers.CharField(source="teacher.full_name", read_only=True)
    class_name = serializers.CharField(source="school_class.name", read_only=True)
    grade_level = serializers.CharField(source="school_class.grade_level", read_only=True)
    section = serializers.CharField(source="school_class.section", read_only=True)
    subject_name = serializers.CharField(source="subject.name", read_only=True)

    class Meta:
        model = TeacherClassAssignment
        fields = [
            "assignment_id",
            "teacher",
            "teacher_name",
            "school_class",
            "class_name",
            "grade_level",
            "section",
            "subject",
            "subject_name",
            "assigned_date",
        ]
        read_only_fields = ["assignment_id", "assigned_date"]


class StudentRemarkSerializer(serializers.ModelSerializer):
    """Serializes STUDENT REMARKS written by teachers about students."""

    teacher_name = serializers.CharField(source="teacher.full_name", read_only=True)
    student_username = serializers.CharField(source="student.user.username", read_only=True)
    student_name = serializers.SerializerMethodField()

    class Meta:
        model = StudentRemark
        fields = [
            "remark_id",
            "teacher",
            "teacher_name",
            "student",
            "student_username",
            "student_name",
            "remark_text",
            "created_at",
        ]
        read_only_fields = ["remark_id", "created_at"]

    def get_student_name(self, obj: StudentRemark) -> str:
        """Return student's full name, falling back to username."""
        return obj.student.user.get_full_name().strip() or obj.student.user.username
