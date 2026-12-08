from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Category, Order, Product

User = get_user_model()


class BaseData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cat = Category.objects.create(name="Hot Coffee", slug="hot-coffee", order=1)
        cls.espresso = Product.objects.create(category=cls.cat, name="Espresso", price=Decimal("79"), description="Bold shot")
        cls.latte = Product.objects.create(category=cls.cat, name="Cafe Latte", price=Decimal("129"))
        cls.gone = Product.objects.create(category=cls.cat, name="Sold Out", price=Decimal("50"), is_available=False)


class PublicPagesTests(BaseData):
    def test_pages_load(self):
        for name in ["home", "menu", "about", "specials", "contact", "cart", "login", "register", "staff_login", "staff_register"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_menu_search_and_empty_state(self):
        r = self.client.get(reverse("menu"), {"q": "espresso"})
        self.assertContains(r, "Espresso")
        self.assertNotContains(r, "Cafe Latte")
        r = self.client.get(reverse("menu"), {"q": "zzzz"})
        self.assertContains(r, "No matching items")

    def test_menu_sort_price_desc(self):
        r = self.client.get(reverse("menu"), {"sort": "price_desc"})
        names = [p.name for p in r.context["page_obj"]]
        self.assertEqual(names[0], "Cafe Latte")

    def test_pagination(self):
        for i in range(15):
            Product.objects.create(category=self.cat, name=f"Extra {i}", price=Decimal("10"))
        r = self.client.get(reverse("menu"))
        self.assertEqual(len(r.context["page_obj"]), 12)
        self.assertTrue(r.context["page_obj"].has_next())


class AuthTests(BaseData):
    def test_register_login_logout(self):
        r = self.client.post(reverse("register"), {
            "username": "asha", "first_name": "Asha", "email": "asha@example.com", "phone": "9876543210",
            "password1": "Str0ng!Pass#1", "password2": "Str0ng!Pass#1"})
        self.assertRedirects(r, reverse("home"))
        user = User.objects.get(username="asha")
        self.assertEqual(user.profile.phone, "9876543210")
        self.client.post(reverse("logout"))
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertTrue(self.client.login(username="asha", password="Str0ng!Pass#1"))

    def test_register_rejects_bad_phone_and_duplicate_email(self):
        User.objects.create_user("bob", "bob@example.com", "x")
        r = self.client.post(reverse("register"), {
            "username": "new", "first_name": "N", "email": "bob@example.com", "phone": "123",
            "password1": "Str0ng!Pass#1", "password2": "Str0ng!Pass#1"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username="new").exists())

    def test_profile_requires_login(self):
        self.assertEqual(self.client.get(reverse("profile")).status_code, 302)


class CartAndCheckoutTests(BaseData):
    def setUp(self):
        User.objects.create_user("cust1", "c1@example.com", "pw12345!x", first_name="Cust")
        self.client.login(username="cust1", password="pw12345!x")

    def test_cart_add_update_remove(self):
        r = self.client.post(reverse("cart_add"), {"product_id": self.espresso.pk, "quantity": 2})
        self.assertEqual(r.json()["count"], 2)
        r = self.client.post(reverse("cart_update"), {"product_id": self.espresso.pk, "quantity": 3})
        self.assertEqual(r.json()["subtotal"], "237")
        r = self.client.post(reverse("cart_remove"), {"product_id": self.espresso.pk})
        self.assertEqual(r.json()["count"], 0)

    def test_unavailable_product_rejected(self):
        r = self.client.post(reverse("cart_add"), {"product_id": self.gone.pk})
        self.assertEqual(r.status_code, 400)

    def test_checkout_creates_order_with_server_side_prices(self):
        self.client.post(reverse("cart_add"), {"product_id": [self.espresso.pk, self.latte.pk]})
        r = self.client.post(reverse("checkout"), {"customer_name": "Ravi", "phone": "9123456789", "email": "", "notes": "less sugar"})
        order = Order.objects.get()
        self.assertRedirects(r, reverse("order_success", args=[order.pk]))
        self.assertEqual(order.total, Decimal("208"))
        self.assertEqual(order.items.count(), 2)
        self.assertEqual(self.client.session.get("cart", {}), {})

    def test_checkout_validation_and_empty_cart(self):
        self.assertRedirects(self.client.get(reverse("checkout")), reverse("cart"))
        self.client.post(reverse("cart_add"), {"product_id": self.espresso.pk})
        r = self.client.post(reverse("checkout"), {"customer_name": "R", "phone": "12345"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)

    def test_guest_must_log_in_to_checkout(self):
        self.client.logout()
        self.client.post(reverse("cart_add"), {"product_id": self.espresso.pk})
        r = self.client.get(reverse("checkout"))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse("login"), r.url)
        self.assertEqual(Order.objects.count(), 0)

    def test_worker_cannot_place_orders(self):
        self.client.logout()
        User.objects.create_user("w1", "w1@example.com", "pw12345!x", is_staff=True)
        self.client.login(username="w1", password="pw12345!x")
        self.client.post(reverse("cart_add"), {"product_id": self.espresso.pk})
        self.assertRedirects(self.client.get(reverse("checkout")), reverse("dashboard"))

    def test_order_confirmation_is_private(self):
        self.client.logout()
        order = Order.objects.create(customer_name="X", phone="9123456789", total=10)
        self.assertEqual(self.client.get(reverse("order_success", args=[order.pk])).status_code, 404)


class StaffTests(BaseData):
    def test_dashboard_blocked_for_customers(self):
        User.objects.create_user("cust", password="pw12345!x")
        self.client.login(username="cust", password="pw12345!x")
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)
        self.assertEqual(self.client.post(reverse("product_toggle", args=[self.espresso.pk])).status_code, 302)
        self.espresso.refresh_from_db()
        self.assertTrue(self.espresso.is_available)

    def test_staff_can_manage_products_and_orders(self):
        User.objects.create_user("boss", password="pw12345!x", is_staff=True)
        self.client.login(username="boss", password="pw12345!x")
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
        self.client.post(reverse("product_toggle", args=[self.espresso.pk]))
        self.espresso.refresh_from_db()
        self.assertFalse(self.espresso.is_available)
        self.client.post(reverse("product_special", args=[self.latte.pk]))
        self.latte.refresh_from_db()
        self.assertTrue(self.latte.is_todays_special)
        r = self.client.post(reverse("product_create"), {
            "name": "Mocha", "category": self.cat.pk, "price": "149", "description": "x", "is_available": "on", "is_vegetarian": "on"})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(Product.objects.filter(name="Mocha").exists())
        order = Order.objects.create(customer_name="X", phone="9123456789", total=10)
        self.client.post(reverse("dashboard_order_detail", args=[order.pk]), {"status": "completed"})
        order.refresh_from_db()
        self.assertEqual(order.status, "completed")


class SeparateLoginTests(BaseData):
    def setUp(self):
        User.objects.create_user("cust", "cust@example.com", "pw12345!x")
        User.objects.create_user("emp01", "emp@example.com", "pw12345!x", is_staff=True)

    def test_customer_login_accepts_customer_only(self):
        r = self.client.post(reverse("login"), {"username": "emp01", "password": "pw12345!x"})
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(r, "worker account")
        r = self.client.post(reverse("login"), {"username": "cust", "password": "pw12345!x"})
        self.assertRedirects(r, reverse("home"))

    def test_worker_login_accepts_workers_only(self):
        r = self.client.post(reverse("staff_login"), {"username": "cust", "password": "pw12345!x"})
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(r, "customer account")
        r = self.client.post(reverse("staff_login"), {"username": "emp01", "password": "pw12345!x"})
        self.assertRedirects(r, reverse("dashboard"))

    def test_dashboard_redirects_to_worker_login(self):
        r = self.client.get(reverse("dashboard"))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse("staff_login"), r.url)

    def test_customer_on_worker_login_page_is_not_looped(self):
        self.client.login(username="cust", password="pw12345!x")
        self.assertEqual(self.client.get(reverse("staff_login")).status_code, 200)

    @override_settings(STAFF_SIGNUP_CODE="SECRET-CODE")
    def test_worker_signup_needs_access_code(self):
        data = {"username": "emp02", "first_name": "Ria", "email": "ria@example.com",
                "password1": "Str0ng!Pass#1", "password2": "Str0ng!Pass#1"}
        r = self.client.post(reverse("staff_register"), {**data, "access_code": "wrong"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username="emp02").exists())
        r = self.client.post(reverse("staff_register"), {**data, "access_code": "SECRET-CODE"})
        self.assertRedirects(r, reverse("dashboard"))
        self.assertTrue(User.objects.get(username="emp02").is_staff)

    @override_settings(STAFF_SIGNUP_CODE="")
    def test_worker_signup_disabled_without_code(self):
        r = self.client.post(reverse("staff_register"), {
            "username": "emp03", "first_name": "Sam", "email": "sam@example.com",
            "password1": "Str0ng!Pass#1", "password2": "Str0ng!Pass#1", "access_code": ""})
        self.assertFalse(User.objects.filter(username="emp03").exists())

    def test_customer_register_never_makes_staff(self):
        self.client.post(reverse("register"), {
            "username": "newcust", "first_name": "N", "email": "n@example.com", "phone": "9876543210",
            "password1": "Str0ng!Pass#1", "password2": "Str0ng!Pass#1", "is_staff": "on"})
        self.assertFalse(User.objects.get(username="newcust").is_staff)


class PhotoUploadTests(BaseData):
    def _png(self, name):
        from io import BytesIO
        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image
        buf = BytesIO()
        Image.new("RGB", (20, 20), (200, 100, 50)).save(buf, "PNG")
        return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")

    def test_bulk_upload_matches_by_file_name(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            User.objects.create_user("boss", password="pw12345!x", is_staff=True)
            self.client.login(username="boss", password="pw12345!x")
            r = self.client.post(reverse("dashboard_photos"), {
                "photos": [self._png("espresso.png"), self._png("nothing-here.png")]})
            self.assertEqual(r.status_code, 200)
            self.espresso.refresh_from_db()
            self.assertTrue(self.espresso.image.name.startswith("products/espresso"))
            self.assertEqual(r.context["report"]["unmatched"], ["nothing-here.png"])

    def test_photo_page_blocked_for_customers(self):
        User.objects.create_user("cust", password="pw12345!x")
        self.client.login(username="cust", password="pw12345!x")
        self.assertEqual(self.client.get(reverse("dashboard_photos")).status_code, 302)


class PhotoLinkTests(BaseData):
    def test_staff_can_set_photo_from_link(self):
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            User.objects.create_user("boss", password="pw12345!x", is_staff=True)
            self.client.login(username="boss", password="pw12345!x")
            from io import BytesIO
            from PIL import Image
            buf = BytesIO(); Image.new("RGB", (10, 10)).save(buf, "PNG")
            with mock.patch("cafe.forms.fetch_image", return_value=(buf.getvalue(), ".png")):
                r = self.client.post(reverse("product_edit", args=[self.espresso.pk]), {
                    "name": "Espresso", "category": self.cat.pk, "price": "79", "description": "x",
                    "is_available": "on", "image_url": "https://example.com/espresso.png"})
            self.assertEqual(r.status_code, 302)
            self.espresso.refresh_from_db()
            self.assertTrue(self.espresso.image.name.startswith("products/link-photo"))

    def test_private_addresses_are_refused(self):
        from .imagefetch import ImageFetchError, fetch_image
        for bad in ["http://127.0.0.1/x.png", "http://localhost/x.png", "ftp://example.com/x.png"]:
            with self.assertRaises(ImageFetchError):
                fetch_image(bad)
