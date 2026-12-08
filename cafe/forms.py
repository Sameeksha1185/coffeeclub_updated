import hmac

from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from django.core.files.base import ContentFile

from .imagefetch import ImageFetchError, fetch_image
from .models import ContactMessage, Order, Product, Profile, Review, phone_validator

User = get_user_model()
MAX_IMAGE_MB = 2


def style(form):
    """Give every widget the site's CSS class."""
    for field in form.fields.values():
        w = field.widget
        if isinstance(w, forms.CheckboxInput):
            w.attrs["class"] = "check"
        elif isinstance(w, forms.FileInput):
            w.attrs["class"] = "form-control"
        else:
            w.attrs["class"] = "form-control"


def validate_image_size(image):
    if image and hasattr(image, "size") and image.size > MAX_IMAGE_MB * 1024 * 1024:
        raise forms.ValidationError(f"Image is too large. Maximum size is {MAX_IMAGE_MB} MB.")
    return image


class StyledForm:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style(self)


class LoginForm(StyledForm, AuthenticationForm):
    """Customer login. Worker accounts must use the worker login page."""

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.is_staff:
            raise forms.ValidationError(
                "This is a worker account. Please use the Worker Login page.", code="staff_account")


class StaffLoginForm(StyledForm, AuthenticationForm):
    """Worker login with an Employee ID. Customer accounts are refused."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Employee ID"
        self.fields["username"].widget.attrs.update({"placeholder": "e.g. barista01", "autofocus": True})

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            raise forms.ValidationError(
                "This is a customer account. Please use the Customer Login page.", code="not_staff")


class StaffRegisterForm(StyledForm, UserCreationForm):
    """Worker sign-up, protected by the owner's access code."""

    first_name = forms.CharField(label="Full name", max_length=60)
    email = forms.EmailField(label="Work email")
    access_code = forms.CharField(
        label="Worker access code", widget=forms.PasswordInput(render_value=False),
        help_text="Ask the café owner for this code.")

    class Meta:
        model = User
        fields = ("username", "first_name", "email")
        labels = {"username": "Employee ID"}

    def clean_access_code(self):
        expected = getattr(settings, "STAFF_SIGNUP_CODE", "")
        given = self.cleaned_data.get("access_code", "")
        if not expected:
            raise forms.ValidationError("Worker sign-up is switched off. Ask the owner to create your account.")
        if not hmac.compare_digest(given.encode(), expected.encode()):
            raise forms.ValidationError("That access code is not correct.")
        return given

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        user.is_staff = True
        if commit:
            user.save()
        return user


class RegisterForm(StyledForm, UserCreationForm):
    first_name = forms.CharField(label="Full name", max_length=60)
    email = forms.EmailField()
    phone = forms.CharField(max_length=10, validators=[phone_validator], help_text="10-digit mobile number")

    class Meta:
        model = User
        fields = ("username", "first_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        if commit:
            user.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.phone = self.cleaned_data["phone"]
            profile.save()
        return user


class UserUpdateForm(StyledForm, forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This email is used by another account.")
        return email


class ProfileUpdateForm(StyledForm, forms.ModelForm):
    class Meta:
        model = Profile
        fields = ("phone", "image")
        widgets = {"image": forms.FileInput(attrs={"accept": "image/*"})}

    def clean_image(self):
        return validate_image_size(self.cleaned_data.get("image"))


class CheckoutForm(StyledForm, forms.ModelForm):
    class Meta:
        model = Order
        fields = ("customer_name", "phone", "email", "notes")
        widgets = {"notes": forms.Textarea(attrs={"rows": 3, "placeholder": "Less sugar, extra spicy, table number..."})}
        labels = {"customer_name": "Full name", "phone": "Phone number", "email": "Email (optional)"}


class ContactForm(StyledForm, forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ("name", "email", "message")
        widgets = {"message": forms.Textarea(attrs={"rows": 5})}


class ReviewForm(StyledForm, forms.ModelForm):
    rating = forms.IntegerField(min_value=1, max_value=5)

    class Meta:
        model = Review
        fields = ("rating", "comment")
        widgets = {"comment": forms.Textarea(attrs={"rows": 3, "placeholder": "Tell us about your visit..."})}


class ProductForm(StyledForm, forms.ModelForm):
    image_url = forms.URLField(
        required=False, label="Or paste a photo link",
        help_text="Use a direct picture link (right-click the photo, 'Copy image address'). Ignored if you upload a file above.")

    class Meta:
        model = Product
        fields = (
            "name", "category", "description", "price", "image", "is_available",
            "is_vegetarian", "is_bestseller", "is_chefs_pick", "is_todays_special",
        )
        widgets = {"description": forms.Textarea(attrs={"rows": 3}), "image": forms.FileInput(attrs={"accept": "image/*"})}

    def clean_image(self):
        img = self.cleaned_data.get("image")
        if img and hasattr(img, "size") and img.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Image is too large. Maximum size is 5 MB.")
        return img

    def clean(self):
        data = super().clean()
        self._fetched = None
        url = data.get("image_url")
        if url and not data.get("image") and "image_url" not in self.errors:
            try:
                self._fetched = fetch_image(url)
            except ImageFetchError as e:
                self.add_error("image_url", str(e))
        return data

    def save(self, commit=True):
        product = super().save(commit=False)
        if self._fetched:
            raw, ext = self._fetched
            product.image.save(f"link-photo{ext}", ContentFile(raw), save=False)
        if commit:
            product.save()
            self.save_m2m()
        return product
