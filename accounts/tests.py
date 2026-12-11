from django.test import TestCase
from django.urls import reverse
from unittest.mock import mock_open, patch

import json

from .views import LOGIN_COOKIE


class AccountLoginTests(TestCase):
    def test_citizen_login_sets_cookie_and_opens_citizen_page(self):
        citizens = [
            {"personenId": "P-0815", "passwort": "geheim"},
        ]
        with patch(
            "builtins.open",
            mock_open(read_data=json.dumps(citizens)),
        ):
            response = self.client.post(
                reverse("login"),
                {
                    "account_type": "citizen",
                    "username": "P-0815",
                    "password": "geheim",
                },
            )

        self.assertRedirects(response, reverse("person"))
        self.assertIn(LOGIN_COOKIE, response.cookies)
        self.assertTrue(response.cookies[LOGIN_COOKIE]["httponly"])
        self.assertEqual(self.client.get(reverse("person")).status_code, 200)

    def test_business_login_opens_business_page(self):
        businesses = [
            {"unternehmenId": "U-2030", "passwort": "geheim"},
        ]
        with patch(
            "builtins.open",
            mock_open(read_data=json.dumps(businesses)),
        ):
            response = self.client.post(
                reverse("login"),
                {
                    "account_type": "business",
                    "username": "U-2030",
                    "password": "geheim",
                },
            )

        self.assertRedirects(response, reverse("unternehmen"))
        self.assertEqual(self.client.get(reverse("unternehmen")).status_code, 200)
        self.assertRedirects(self.client.get(reverse("person")), reverse("login"))

    def test_wrong_password_is_rejected(self):
        citizens = [
            {"personenId": "P-0815", "passwort": "richtig"},
        ]
        with patch(
            "builtins.open",
            mock_open(read_data=json.dumps(citizens)),
        ):
            response = self.client.post(
                reverse("login"),
                {
                    "account_type": "citizen",
                    "username": "P-0815",
                    "password": "falsch",
                },
            )

        self.assertContains(response, "Anmeldedaten oder Kontotyp sind nicht korrekt.")
        self.assertNotIn(LOGIN_COOKIE, self.client.cookies)

    def test_dashboard_redirects_when_cookie_is_missing_or_invalid(self):
        self.assertRedirects(self.client.get(reverse("person")), reverse("login"))

        self.client.cookies[LOGIN_COOKIE] = "ungültiges-cookie"
        self.assertRedirects(self.client.get(reverse("person")), reverse("login"))

    def test_logout_deletes_login_cookie(self):
        with patch(
            "builtins.open",
            mock_open(read_data=json.dumps([
                {"personenId": "P-0815", "passwort": "geheim"},
            ])),
        ):
            self.client.post(
                reverse("login"),
                {
                    "account_type": "citizen",
                    "username": "P-0815",
                    "password": "geheim",
                },
            )

        response = self.client.post(reverse("logout"))

        self.assertRedirects(response, reverse("login"))
        self.assertEqual(response.cookies[LOGIN_COOKIE]["max-age"], 0)
        self.assertRedirects(self.client.get(reverse("person")), reverse("login"))
