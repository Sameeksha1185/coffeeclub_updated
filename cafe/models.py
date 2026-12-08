from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Sum
from django.templatetags.static import static
from django.utils.text import slugify

phone_validator = RegexValidator(
    r"^[6-9]\d{9}$", "Enter a valid 10-digit Indian mobile number (starting with 6-9)."
)


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    description = models.CharField(max_length=200, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def cover_url(self):
        product = self.products.exclude(image="").first()
        return product.image.url if product else static("img/placeholder.jpg")


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    image = models.ImageField(upload_to="products/", blank=True)
    is_available = models.BooleanField("available", default=True)
    is_vegetarian = models.BooleanField("vegetarian", default=True)
    is_bestseller = models.BooleanField("bestseller", default=False)
    is_chefs_pick = models.BooleanField("chef's pick", default=False)
    is_todays_special = models.BooleanField("today's special", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["category__order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or "item"
            slug, n = base, 2
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{n}"
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)
        if self.is_todays_special:  # only one featured product at a time
            Product.objects.exclude(pk=self.pk).filter(is_todays_special=True).update(is_todays_special=False)

    @property
    def image_url(self):
        return self.image.url if self.image else static("img/placeholder.jpg")


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    phone = models.CharField(max_length=10, blank=True, validators=[phone_validator])
    image = models.ImageField(upload_to="profiles/", blank=True)

    def __str__(self):
        return f"Profile of {self.user}"

    @property
    def points(self):
        """1 point per ₹10 spent on COMPLETED orders. Derived from real orders only."""
        total = self.user.orders.filter(status=Order.COMPLETED).aggregate(t=Sum("total"))["t"] or Decimal("0")
        return int(total // 10)

    @property
    def tier(self):
        p = self.points
        if p >= 500:
            return "Gold"
        if p >= 200:
            return "Silver"
        return "Member"


class Order(models.Model):
    PENDING, PREPARING, READY, COMPLETED, CANCELLED = "pending", "preparing", "ready", "completed", "cancelled"
    STATUS_CHOICES = [
        (PENDING, "Pending"),
        (PREPARING, "Preparing"),
        (READY, "Ready"),
        (COMPLETED, "Completed"),
        (CANCELLED, "Cancelled"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="orders")
    customer_name = models.CharField("name", max_length=100)
    phone = models.CharField(max_length=10, validators=[phone_validator])
    email = models.EmailField(blank=True)
    notes = models.TextField("additional instructions", blank=True, max_length=500)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=PENDING)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.number

    @property
    def number(self):
        return f"CC-{self.pk:05d}" if self.pk else "CC-NEW"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, null=True, blank=True, on_delete=models.SET_NULL, related_name="order_items")
    name = models.CharField(max_length=120)  # snapshot so history survives menu edits
    price = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.PositiveSmallIntegerField(default=1)

    def __str__(self):
        return f"{self.quantity} x {self.name}"

    @property
    def line_total(self):
        return self.price * self.quantity


class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.created_at:%d %b %Y})"


class Review(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(max_length=400)
    approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} - {self.rating}/5"
