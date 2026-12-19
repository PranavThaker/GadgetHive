from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import UserProfile

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Remove password help text
        self.fields['password1'].help_text = None
        self.fields['password2'].help_text = None


class ProfileForm(forms.ModelForm):
    """Edits the profile fields and, optionally, the account's username."""
    username = forms.CharField(max_length=150, help_text="Letters, digits and @/./+/-/_ only.")

    class Meta:
        model = UserProfile
        fields = ("username", "phone", "address", "city", "state", "pincode")

    field_order = ["username", "phone", "address", "city", "state", "pincode"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = self.instance.user
        self.fields["username"].initial = self.user.username
        self.fields["username"].validators.extend(User._meta.get_field("username").validators)
        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError("That username is already taken.")
        return username

    def save(self, commit=True):
        profile = super().save(commit=commit)
        if commit and self.user.username != self.cleaned_data["username"]:
            self.user.username = self.cleaned_data["username"]
            self.user.save(update_fields=["username"])
        return profile

    def clean_pincode(self):
        pincode = self.cleaned_data["pincode"].strip()
        if pincode and not (pincode.isdigit() and len(pincode) == 6):
            raise forms.ValidationError("Enter a valid 6-digit pincode.")
        return pincode
