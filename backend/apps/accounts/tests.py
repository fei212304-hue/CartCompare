from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status

from rest_framework.authtoken.models import Token
from apps.comparisons.models import ComparisonSession

User = get_user_model()


class AccountAndIsolationTests(APITestCase):
    def test_register_returns_token(self):
        response = self.client.post("/api/auth/register/", {
            "username": "student_one", "email": "one@example.com", "password": "CartCompare!2026",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["token"])
        self.assertTrue(User.objects.filter(username="student_one").exists())

    def test_private_api_requires_authentication(self):
        response = self.client.post("/api/comparisons/", {"name": "private"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_cannot_read_another_users_session(self):
        user_a = User.objects.create_user(username="user_a", password="CartCompare!2026")
        user_b = User.objects.create_user(username="user_b", password="CartCompare!2026")
        session = ComparisonSession.objects.create(owner=user_a, name="private session")
        token_b = Token.objects.create(user=user_b)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token_b.key}")
        response = self.client.get(f"/api/comparisons/{session.id}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_logout_invalidates_token(self):
        user = User.objects.create_user(username="logout_user", password="CartCompare!2026")
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = self.client.post("/api/auth/logout/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Token.objects.filter(key=token.key).exists())
        self.assertEqual(self.client.get("/api/comparisons/history/").status_code, 401)

    def test_user_history_only_returns_own_sessions(self):
        user_a = User.objects.create_user(username="user_a2", password="CartCompare!2026")
        user_b = User.objects.create_user(username="user_b2", password="CartCompare!2026")
        ComparisonSession.objects.create(owner=user_a, name="A session")
        ComparisonSession.objects.create(owner=user_b, name="B session")
        token_a = Token.objects.create(user=user_a)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token_a.key}")
        response = self.client.get("/api/comparisons/history/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["name"], "A session")
