
import pytest

from django.contrib.auth.models import User
from django.urls import reverse

from accounts.forms import RegisterForm
from accounts.serializers import RegisterSerializer

pytestmark = pytest.mark.django_db


def test_registration_form_rejects_duplicate_email(user):
    form = RegisterForm(
        data={
            "username": "new_user",
            "email": user.email.upper(),
            "password1": "AnotherSafePass123!",
            "password2": "AnotherSafePass123!",
        }
    )

    assert not form.is_valid()
    assert "email" in form.errors


def test_register_serializer_rejects_duplicate_email(user):
    serializer = RegisterSerializer(
        data={
            "username": "new_api_user",
            "email": user.email.upper(),
            "password": "AnotherSafePass123!",
        }
    )

    assert not serializer.is_valid()
    assert "email" in serializer.errors


def test_register_serializer_hashes_password():
    serializer = RegisterSerializer(
        data={
            "username": "created_api_user",
            "email": "created@example.com",
            "password": "AnotherSafePass123!",
        }
    )

    assert serializer.is_valid(), serializer.errors

    created = serializer.save()

    assert created.password != "AnotherSafePass123!"
    assert created.check_password("AnotherSafePass123!")


def test_register_page_gets_rendered(client):
    response = client.get(reverse("register"))

    assert response.status_code == 200
    assert "form" in response.context


def test_registration_page_creates_user_and_logs_them_in(client):
    response = client.post(
        reverse("register"),
        {
            "username": "new_web_user",
            "email": "newweb@example.com",
            "password1": "AnotherSafePass123!",
            "password2": "AnotherSafePass123!",
        },
    )

    assert response.status_code == 302

    created = User.objects.get(username="new_web_user")

    assert created.check_password("AnotherSafePass123!")
    assert int(client.session["_auth_user_id"]) == created.pk
