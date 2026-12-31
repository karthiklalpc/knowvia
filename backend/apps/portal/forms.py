"""Forms used by Knowvia Login, Join/Sign-Up, Password Reset, Member Hub, and Admin Dashboard."""

from django import forms
from django.contrib.auth.models import User
from apps.accounts.models import UserProfile
from apps.learning.models import DoubtLog, Institute, RecordedClass


class AdminLoginForm(forms.Form):
    """Validates username-or-email and password input on the unified Knowvia Sign-In page."""

    username = forms.CharField(
        max_length=150,
        label="Username or Email",
        widget=forms.TextInput(
            attrs={
                "placeholder": "Enter username or email",
                "autocomplete": "username",
                "class": "form-input",
                "id": "id_username",
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "Enter password",
                "autocomplete": "current-password",
                "class": "form-input",
                "id": "id_password",
            }
        ),
    )


class JoinKnowviaForm(forms.Form):
    """Allows any Student, Teacher, or Parent to create a Knowvia account."""

    ROLE_CHOICES = [
        (UserProfile.Role.STUDENT, "Student"),
        (UserProfile.Role.TEACHER, "Teacher"),
        (UserProfile.Role.PARENT, "Parent (Optional)"),
    ]

    full_name = forms.CharField(
        max_length=120,
        required=False,
        label="Full Name",
        widget=forms.TextInput(
            attrs={"placeholder": "e.g. Ananya Raj", "class": "form-input", "id": "id_full_name"}
        ),
    )
    username = forms.CharField(
        max_length=150,
        label="Username",
        widget=forms.TextInput(
            attrs={"placeholder": "Choose a username", "autocomplete": "username", "class": "form-input", "id": "id_reg_username"}
        ),
    )
    email = forms.EmailField(
        label="Email Address",
        widget=forms.EmailInput(
            attrs={"placeholder": "name@example.com", "autocomplete": "email", "class": "form-input", "id": "id_email"}
        ),
    )
    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        initial=UserProfile.Role.STUDENT,
        label="Join As",
        widget=forms.Select(attrs={"class": "form-input", "id": "id_role"}),
    )
    learning_level = forms.ChoiceField(
        choices=UserProfile.LearningLevel.choices,
        initial=UserProfile.LearningLevel.BEGINNER,
        label="Preferred Explanation Level",
        widget=forms.Select(attrs={"class": "form-input", "id": "id_learning_level"}),
    )
    password = forms.CharField(
        min_length=6,
        label="Password",
        widget=forms.PasswordInput(
            attrs={"placeholder": "Create password (min 6 chars)", "autocomplete": "new-password", "class": "form-input", "id": "id_reg_password"}
        ),
    )
    confirm_password = forms.CharField(
        min_length=6,
        label="Confirm Password",
        widget=forms.PasswordInput(
            attrs={"placeholder": "Re-enter password", "autocomplete": "new-password", "class": "form-input", "id": "id_reg_confirm_password"}
        ),
    )

    def clean_username(self) -> str:
        """Reject usernames that already exist in PostgreSQL (case-insensitive)."""
        value = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=value).exists():
            raise forms.ValidationError("This username is already taken.")
        return value

    def clean_email(self) -> str:
        """Reject duplicate email addresses across Knowvia accounts."""
        value = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return value

    def clean(self) -> dict:
        """Ensure both password fields match before creating the user account."""
        cleaned = super().clean()
        if cleaned.get("password") and cleaned.get("confirm_password"):
            if cleaned["password"] != cleaned["confirm_password"]:
                raise forms.ValidationError("Passwords do not match.")
        return cleaned


class QuickDoubtForm(forms.ModelForm):
    """Allows any logged-in learner to log a CBSE Class 10 Science doubt from the portal."""

    class Meta:
        model = DoubtLog
        fields = ["chapter", "input_mode", "explanation_level", "question_text"]
        widgets = {
            "chapter": forms.Select(attrs={"class": "form-input"}),
            "input_mode": forms.Select(attrs={"class": "form-input"}),
            "explanation_level": forms.Select(attrs={"class": "form-input"}),
            "question_text": forms.Textarea(
                attrs={
                    "class": "form-input",
                    "rows": 3,
                    "placeholder": "Ask your doubt here (e.g. Explain Ohm's Law with a simple example)...",
                }
            ),
        }


class ForgotPasswordForm(forms.Form):
    """Validates a username or email submitted on the Forgot Password page."""

    identifier = forms.CharField(
        max_length=150,
        label="Username or Email",
        widget=forms.TextInput(
            attrs={
                "placeholder": "Enter your username or email",
                "autocomplete": "email",
                "class": "form-input",
                "id": "id_identifier",
            }
        ),
    )


class ResetPasswordConfirmForm(forms.Form):
    """Validates and confirms a new password submitted via a signed reset link."""

    new_password = forms.CharField(
        min_length=6,
        label="New Password",
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "Enter new password (min 6 chars)",
                "autocomplete": "new-password",
                "class": "form-input",
                "id": "id_new_password",
            }
        ),
    )
    confirm_password = forms.CharField(
        min_length=6,
        label="Confirm Password",
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "Re-enter new password",
                "autocomplete": "new-password",
                "class": "form-input",
                "id": "id_confirm_password",
            }
        ),
    )

    def clean(self) -> dict:
        """Ensure both new password fields match before updating PostgreSQL."""
        cleaned = super().clean()
        pwd1 = cleaned.get("new_password")
        pwd2 = cleaned.get("confirm_password")
        if pwd1 and pwd2 and pwd1 != pwd2:
            raise forms.ValidationError("Both passwords must match.")
        return cleaned


class InstituteForm(forms.ModelForm):
    """Allows Platform Admins to add a new institute directly from the dashboard."""

    class Meta:
        model = Institute
        fields = ["name", "code", "city", "board"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-input", "placeholder": "e.g. Nalanda Science Academy"}),
            "code": forms.TextInput(attrs={"class": "form-input", "placeholder": "e.g. KVA-CLT-03"}),
            "city": forms.TextInput(attrs={"class": "form-input", "placeholder": "e.g. Kozhikode"}),
            "board": forms.TextInput(attrs={"class": "form-input", "placeholder": "CBSE"}),
        }


class RecordedClassQuickForm(forms.ModelForm):
    """Allows admins to register a new recorded class from the dashboard."""

    class Meta:
        model = RecordedClass
        fields = ["title", "institute", "chapter", "duration_minutes", "checkpoint_count", "video_url", "status"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-input", "placeholder": "Lesson title"}),
            "institute": forms.Select(attrs={"class": "form-input"}),
            "chapter": forms.Select(attrs={"class": "form-input"}),
            "duration_minutes": forms.NumberInput(attrs={"class": "form-input", "min": 1}),
            "checkpoint_count": forms.NumberInput(attrs={"class": "form-input", "min": 0}),
            "video_url": forms.URLInput(attrs={"class": "form-input", "placeholder": "https://..."}),
            "status": forms.Select(attrs={"class": "form-input"}),
        }
