import pytest
from model_bakery import baker
from apps.users.models import CustomUser, UserProfile

pytestmark = pytest.mark.django_db


def test_custom_user_str():
    user = baker.make(CustomUser, username="testuser", role="customer")
    assert str(user) == f"{user.username} ({user.role})"


def test_custom_user_email_is_unique():
    baker.make(CustomUser, email="email@example.com")
    with pytest.raises(Exception):
        CustomUser.objects.create_user(username="other", email="email@example.com", password="123")


def test_custom_user_fields():
    user = baker.make(CustomUser, phone="123456789", is_email_verified=True)
    assert user.phone == "123456789"
    assert user.is_email_verified


def test_user_profile_str():
    user = baker.make(CustomUser)
    profile = user.profile
    assert str(profile) == f"Profile of {profile.user.username}"


def test_user_profile_related_name():
    user = baker.make(CustomUser)
    profile = user.profile
    assert user.profile == profile
