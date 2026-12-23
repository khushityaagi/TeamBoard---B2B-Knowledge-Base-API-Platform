from io import StringIO

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.management import call_command
from rest_framework import status
from rest_framework.test import APITestCase

from api.models import Company, KBEntry, QueryLog

PASSWORD = "Str0ng-pass-123"


class BaseTest(APITestCase):
    def setUp(self):
        cache.clear()  # reset throttle counters between tests

    def register(self, username="acmecorp", **extra):
        body = {
            "username": username,
            "password": PASSWORD,
            "company_name": "Acme Corp",
            "email": "dev@acmecorp.com",
            **extra,
        }
        return self.client.post("/api/auth/register/", body, format="json")

    def authenticate_as(self, username="acmecorp"):
        token = self.register(username).data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def query(self, body):
        return self.client.post("/api/kb/query/", body, format="json")


class SignalTests(BaseTest):
    def test_new_user_gets_company_and_key(self):
        user = User.objects.create_user("sig", "sig@example.com", PASSWORD)
        self.assertEqual(user.company.role, Company.Role.CLIENT)
        self.assertGreaterEqual(len(user.company.api_key), 43)

    def test_saving_again_keeps_the_same_company(self):
        user = User.objects.create_user("sig", password=PASSWORD)
        key = user.company.api_key
        user.email = "new@example.com"
        user.save()
        self.assertEqual(Company.objects.get(user=user).api_key, key)


class AuthTests(BaseTest):
    def test_register(self):
        response = self.register()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(set(response.data), {"username", "company_name", "api_key", "access"})
        self.assertEqual(response.data["company_name"], "Acme Corp")

    def test_register_ignores_role_and_api_key(self):
        self.register(role="admin", api_key="chosen-by-client")
        company = Company.objects.get()
        self.assertEqual(company.role, Company.Role.CLIENT)
        self.assertNotEqual(company.api_key, "chosen-by-client")

    def test_duplicate_username(self):
        self.register()
        self.assertEqual(self.register().status_code, status.HTTP_400_BAD_REQUEST)

    def test_weak_password(self):
        response = self.register(password="123")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(User.objects.exists())

    def test_login(self):
        key = self.register().data["api_key"]
        response = self.client.post(
            "/api/auth/login/", {"username": "acmecorp", "password": PASSWORD}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["api_key"], key)
        self.assertIn("access", response.data)

    def test_login_wrong_password(self):
        self.register()
        response = self.client.post(
            "/api/auth/login/", {"username": "acmecorp", "password": "nope"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class QueryTests(BaseTest):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_kb", stdout=StringIO())

    def test_requires_token(self):
        response = self.query({"search": "jwt"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(QueryLog.objects.exists())

    def test_matches_are_case_insensitive_and_logged(self):
        self.authenticate_as()
        response = self.query({"search": "SELECT_RELATED"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        self.assertEqual(QueryLog.objects.get().results_count, 2)

    def test_searches_answers_too(self):
        self.authenticate_as()
        self.assertEqual(self.query({"search": "load balancer"}).data["count"], 1)

    def test_no_match_is_still_logged(self):
        self.authenticate_as()
        response = self.query({"search": "zzzz"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["results"], [])
        self.assertEqual(QueryLog.objects.get().results_count, 0)

    def test_invalid_search_is_rejected_and_not_logged(self):
        self.authenticate_as()
        for body in ({}, {"search": ""}, {"search": "   "}, {"search": None}, {"search": "a" * 256}):
            with self.subTest(body=body):
                self.assertEqual(self.query(body).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(QueryLog.objects.exists())

    def test_seed_is_repeatable(self):
        before = KBEntry.objects.count()
        call_command("seed_kb", stdout=StringIO())
        self.assertEqual(KBEntry.objects.count(), before)


class UsageSummaryTests(BaseTest):
    URL = "/api/admin/usage-summary/"

    def test_requires_token(self):
        self.assertEqual(self.client.get(self.URL).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_client_and_superuser_without_role_are_forbidden(self):
        self.authenticate_as()
        User.objects.update(is_staff=True, is_superuser=True)
        self.assertEqual(self.client.get(self.URL).status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_sees_stats(self):
        self.authenticate_as("first")
        self.query({"search": "jwt"})
        self.query({"search": "jwt"})
        self.authenticate_as("second")
        for term in ("a", "b", "c", "d", "e"):
            self.query({"search": term})
        call_command("make_admin", "second", stdout=StringIO())

        response = self.client.get(self.URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["total_queries"], 7)
        self.assertEqual(response.data["active_companies"], 2)
        self.assertEqual(len(response.data["top_search_terms"]), 5)
        self.assertEqual(response.data["top_search_terms"][0], {"search_term": "jwt", "count": 2})
