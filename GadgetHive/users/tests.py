from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class UserTests(TestCase):
    def test_register_creates_user_and_profile(self):
        resp = self.client.post(reverse("users:register"), {
            "username": "newbie", "email": "n@example.com",
            "password1": "Str0ng-Pass!42", "password2": "Str0ng-Pass!42",
        })
        self.assertRedirects(resp, reverse("users:login"))
        self.assertTrue(User.objects.get(username="newbie").profile)

    def test_register_requires_email(self):
        resp = self.client.post(reverse("users:register"), {
            "username": "x", "password1": "Str0ng-Pass!42", "password2": "Str0ng-Pass!42",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(username="x").exists())

    def test_profile_requires_login(self):
        self.assertEqual(self.client.get(reverse("users:profile")).status_code, 302)
        self.assertEqual(self.client.get(reverse("users:profile_edit")).status_code, 302)

    def test_profile_edit(self):
        User.objects.create_user("alice", password="pw12345!x")
        self.client.login(username="alice", password="pw12345!x")
        bad = self.client.post(reverse("users:profile_edit"), {"pincode": "abc"})
        self.assertEqual(bad.status_code, 200)
        ok = self.client.post(reverse("users:profile_edit"), {
            "address": "1 Main", "city": "Pune", "state": "MH", "pincode": "411001", "phone": "999",
        })
        self.assertRedirects(ok, reverse("users:profile"))
        self.assertEqual(User.objects.get(username="alice").profile.city, "Pune")
        self.assertContains(self.client.get(reverse("users:profile")), "Pune")

    def test_logout_is_post_only(self):
        User.objects.create_user("alice", password="pw12345!x")
        self.client.login(username="alice", password="pw12345!x")
        self.assertEqual(self.client.get(reverse("users:logout")).status_code, 405)
        self.client.post(reverse("users:logout"))
        self.assertEqual(self.client.get(reverse("users:profile")).status_code, 302)
