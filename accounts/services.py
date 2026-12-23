
from django.contrib.auth import get_user_model

User = get_user_model()


class ProfileService:
    """
    Handles retrieving and updating the authenticated user's profile.
    """

    EDITABLE_FIELDS = {
        "email",
        "first_name",
        "last_name",
        "phone_number",
    }

    @staticmethod
    def get_profile(user):
        """Return the authenticated user's own profile."""
        if not user or not user.is_authenticated:
            raise ValueError("An authenticated user is required.")

        return user

    @classmethod
    def update_profile(cls, user, validated_data):
        """Update only the allowed profile fields."""
        profile = cls.get_profile(user)
        updated_fields = []

        for field, value in validated_data.items():
            if field in cls.EDITABLE_FIELDS:
                setattr(profile, field, value)
                updated_fields.append(field)

        if updated_fields:
            profile.save(update_fields=updated_fields)

        return profile
