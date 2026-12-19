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
        bad = self.client.post(reverse("users:profile_edit"), {"username": "alice", "pincode": "abc"})
        self.assertEqual(bad.status_code, 200)
        ok = self.client.post(reverse("users:profile_edit"), {
            "username": "alice", "address": "1 Main", "city": "Pune", "state": "MH", "pincode": "411001", "phone": "999",
        })
        self.assertRedirects(ok, reverse("users:profile"))
        self.assertEqual(User.objects.get(username="alice").profile.city, "Pune")
        self.assertContains(self.client.get(reverse("users:profile")), "Pune")

    def test_username_can_be_changed(self):
        User.objects.create_user("alice", password="pw12345!x")
        User.objects.create_user("bob", password="pw12345!x")
        self.client.login(username="alice", password="pw12345!x")
        data = {"phone": "", "address": "", "city": "", "state": "", "pincode": ""}
        taken = self.client.post(reverse("users:profile_edit"), {**data, "username": "BOB"})
        self.assertEqual(taken.status_code, 200)
        self.assertContains(taken, "already taken")
        bad = self.client.post(reverse("users:profile_edit"), {**data, "username": "no spaces"})
        self.assertEqual(bad.status_code, 200)
        ok = self.client.post(reverse("users:profile_edit"), {**data, "username": "alice2"})
        self.assertRedirects(ok, reverse("users:profile"))
        self.assertTrue(User.objects.filter(username="alice2").exists())
        # still logged in after the rename
        self.assertEqual(self.client.get(reverse("users:profile")).status_code, 200)

    def test_logout_is_post_only(self):
        User.objects.create_user("alice", password="pw12345!x")
        self.client.login(username="alice", password="pw12345!x")
        self.assertEqual(self.client.get(reverse("users:logout")).status_code, 405)
        self.client.post(reverse("users:logout"))
        self.assertEqual(self.client.get(reverse("users:profile")).status_code, 302)


class PasswordResetTests(TestCase):
    def test_reset_flow_sends_email_and_changes_password(self):
        import re
        from django.core import mail
        User.objects.create_user("alice", email="a@example.com", password="OldPass!12345")
        resp = self.client.post(reverse("users:password_reset"), {"email": "a@example.com"})
        self.assertRedirects(resp, reverse("users:password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)
        link = re.search(r"http://testserver(\S+)", mail.outbox[0].body).group(1)
        page = self.client.get(link, follow=True)
        post_url = page.redirect_chain[-1][0] if page.redirect_chain else link
        self.client.post(post_url, {"new_password1": "NewPass!98765", "new_password2": "NewPass!98765"})
        self.assertTrue(self.client.login(username="alice", password="NewPass!98765"))

    def test_unknown_email_does_not_leak(self):
        from django.core import mail
        resp = self.client.post(reverse("users:password_reset"), {"email": "nobody@example.com"})
        self.assertRedirects(resp, reverse("users:password_reset_done"))
        self.assertEqual(len(mail.outbox), 0)

    def test_duplicate_email_rejected_at_registration(self):
        User.objects.create_user("alice", email="a@example.com", password="pw12345!x")
        resp = self.client.post(reverse("users:register"), {
            "username": "other", "email": "A@example.com",
            "password1": "Str0ng-Pass!42", "password2": "Str0ng-Pass!42",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(username="other").exists())

    def test_login_shows_error_and_reset_link(self):
        resp = self.client.post(reverse("users:login"), {"username": "x", "password": "y"})
        self.assertContains(resp, "password didn't match")
        self.assertContains(resp, reverse("users:password_reset"))
