from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.files.base import ContentFile
from django.core.files.images import get_image_dimensions
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from functools import wraps
from pathlib import Path
from django.template.loader import render_to_string
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .cart import MAX_QTY, Cart
from .forms import (CheckoutForm, ContactForm, ProductForm, ProfileUpdateForm,
                    RegisterForm, ReviewForm, StaffLoginForm, StaffRegisterForm, UserUpdateForm)
from .models import Category, Order, OrderItem, Product, Review

DRINK_SLUGS = ["hot-coffee", "cold-coffee", "milkshakes", "mocktails", "khatta-meetha", "tea-refreshments", "signature-specials"]
SNACK_SLUGS = ["fries-snacks", "sandwiches-wraps", "pizza-garlic-bread", "burgers"]
DESSERT_SLUGS = ["desserts"]

MOODS = {
    "energy": {"label": "Need Energy?", "hint": "Coffee & cold coffee", "slugs": ["hot-coffee", "cold-coffee"]},
    "sweet": {"label": "Feeling Sweet?", "hint": "Milkshakes & desserts", "slugs": ["milkshakes", "desserts"]},
    "spicy": {"label": "Craving Spicy?", "hint": "Fries, burgers & snacks", "slugs": ["fries-snacks", "burgers"]},
    "refresh": {"label": "Need Refreshment?", "hint": "Mocktails & fizzy drinks", "slugs": ["mocktails", "khatta-meetha"]},
}

staff_required = user_passes_test(lambda u: u.is_active and u.is_staff, login_url="staff_login")


def customer_required(view):
    """Only signed-in CUSTOMERS may place orders. Guests are sent to login, workers to their dashboard."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.info(request, "Please log in (or create a customer account) to place your order.")
            return redirect(f"{reverse_lazy('login')}?next={request.path}")
        if request.user.is_staff:
            messages.info(request, "Worker accounts manage the café and cannot place orders. Use a customer account to order.")
            return redirect("dashboard")
        return view(request, *args, **kwargs)

    return wrapper


def fmt_money(value):
    return f"{Decimal(value):,.2f}".rstrip("0").rstrip(".")


# --------------------------------------------------------------------- public
def trending_drinks():
    top = (
        OrderItem.objects.filter(product__category__slug__in=DRINK_SLUGS, product__is_available=True)
        .values("product").annotate(q=Sum("quantity")).order_by("-q")[:4]
    )
    ids = [t["product"] for t in top]
    if ids:
        by_id = {p.pk: p for p in Product.objects.filter(pk__in=ids).select_related("category")}
        return [by_id[i] for i in ids if i in by_id]
    return list(Product.objects.filter(is_available=True, category__slug__in=DRINK_SLUGS, is_bestseller=True).select_related("category")[:4])


def home(request):
    avail = Product.objects.filter(is_available=True).select_related("category")
    ctx = {
        "categories": Category.objects.exclude(slug="hangout-combos"),
        "bestsellers": avail.filter(is_bestseller=True)[:8],
        "signature": avail.filter(category__slug="signature-specials").order_by("-is_chefs_pick", "name")[:5],
        "todays_special": avail.filter(is_todays_special=True).first(),
        "trending": trending_drinks(),
        "snacks": avail.filter(category__slug__in=SNACK_SLUGS).order_by("-is_chefs_pick", "-is_bestseller", "name")[:4],
        "combos": avail.filter(category__slug="hangout-combos")[:4],
        "reviews": Review.objects.filter(approved=True).select_related("user")[:6],
        "moods": MOODS,
        "review_form": ReviewForm() if request.user.is_authenticated else None,
    }
    # Combo builder options come straight from the database.
    options = {"beverage": DRINK_SLUGS, "snack": SNACK_SLUGS, "dessert": DESSERT_SLUGS}
    builder = {}
    for group, slugs in options.items():
        builder[group] = [
            {"id": p.pk, "name": p.name, "price": str(p.price), "image": p.image_url}
            for p in avail.filter(category__slug__in=slugs).order_by("name")
        ]
    ctx["builder"] = builder
    return render(request, "home.html", ctx)


def menu(request):
    qs = Product.objects.select_related("category")
    cat = request.GET.get("category", "").strip()
    q = request.GET.get("q", "").strip()
    sort = request.GET.get("sort", "")
    if cat:
        qs = qs.filter(category__slug=cat)
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q) | Q(category__name__icontains=q))
    ordering = {"price_asc": ("price", "name"), "price_desc": ("-price", "name"), "name": ("name",)}
    qs = qs.order_by(*ordering.get(sort, ("category__order", "name")))

    page_obj = Paginator(qs, 12).get_page(request.GET.get("page"))  # pagination (lab requirement)
    params = request.GET.copy()
    params.pop("page", None)
    return render(request, "menu.html", {
        "page_obj": page_obj,
        "active_category": cat,
        "q": q,
        "sort": sort,
        "querystring": params.urlencode(),
        "total": page_obj.paginator.count,
    })


def specials(request):
    products = Product.objects.filter(category__slug="signature-specials").order_by("-is_chefs_pick", "name")
    return render(request, "specials.html", {"products": products})


def about(request):
    return render(request, "about.html")


def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Thanks! Your message has been received.")
        return redirect("contact")
    return render(request, "contact.html", {"form": form})


def mood_products(request, mood):
    if mood not in MOODS:
        raise Http404
    products = (
        Product.objects.filter(is_available=True, category__slug__in=MOODS[mood]["slugs"])
        .select_related("category").order_by("-is_bestseller", "-is_chefs_pick", "name")[:8]
    )
    html = render_to_string("partials/_product_grid.html", {"products": products}, request=request)
    return JsonResponse({"html": html})


# ----------------------------------------------------------------------- cart
def _cart_json(cart, **extra):
    data = {"ok": True, "count": cart.count(), "subtotal": fmt_money(cart.subtotal())}
    data.update(extra)
    return JsonResponse(data)


def _int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


@require_POST
def cart_add(request):
    ids = [i for i in (_int(x) for x in request.POST.getlist("product_id")) if i]
    qty = max(1, min(_int(request.POST.get("quantity"), 1), MAX_QTY))
    products = list(Product.objects.filter(pk__in=ids, is_available=True))
    if not products:
        return JsonResponse({"ok": False, "message": "Sorry, this item is currently unavailable."}, status=400)
    cart = Cart(request)
    for p in products:
        cart.add(p.pk, qty)
    msg = f"{products[0].name} added to cart" if len(products) == 1 else f"{len(products)} items added to cart"
    return _cart_json(cart, message=msg)


@require_POST
def cart_update(request):
    pid, qty = _int(request.POST.get("product_id")), _int(request.POST.get("quantity"))
    if pid is None or qty is None:
        return JsonResponse({"ok": False, "message": "Invalid request."}, status=400)
    cart = Cart(request)
    cart.set(pid, qty)
    line_total = "0"
    for line in cart.lines():
        if line["product"].pk == pid:
            line_total = fmt_money(line["total"])
    return _cart_json(cart, line_total=line_total, quantity=cart.data.get(str(pid), 0))


@require_POST
def cart_remove(request):
    pid = _int(request.POST.get("product_id"))
    cart = Cart(request)
    if pid is not None:
        cart.remove(pid)
    return _cart_json(cart, message="Item removed")


def cart_view(request):
    cart = Cart(request)
    return render(request, "cart.html", {"lines": cart.lines(), "subtotal": cart.subtotal()})


@customer_required
def checkout(request):
    cart = Cart(request)
    lines = cart.lines()
    if not lines:
        messages.info(request, "Your cart is empty. Add something delicious first.")
        return redirect("cart")
    initial = {
        "customer_name": request.user.get_full_name() or request.user.username,
        "phone": request.user.profile.phone,
        "email": request.user.email,
    }
    form = CheckoutForm(request.POST or None, initial=initial)
    subtotal = cart.subtotal()
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            order = form.save(commit=False)
            order.user = request.user
            order.total = subtotal
            order.save()
            OrderItem.objects.bulk_create([
                OrderItem(order=order, product=l["product"], name=l["product"].name,
                          price=l["product"].price, quantity=l["quantity"])
                for l in lines
            ])
        cart.clear()
        request.session["last_order"] = order.pk
        return redirect("order_success", pk=order.pk)
    return render(request, "checkout.html", {"form": form, "lines": lines, "subtotal": subtotal})


def order_success(request, pk):
    order = get_object_or_404(Order.objects.prefetch_related("items"), pk=pk)
    allowed = (
        request.session.get("last_order") == order.pk
        or (request.user.is_authenticated and (order.user_id == request.user.pk or request.user.is_staff))
    )
    if not allowed:
        raise Http404
    return render(request, "order_success.html", {"order": order})


# ----------------------------------------------------------------------- auth
def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome to Coffee Club, {user.first_name}!")
        return redirect("home")
    return render(request, "registration/register.html", {"form": form})


class StaffLoginView(LoginView):
    """Separate sign-in page for workers (Employee ID + password)."""

    template_name = "registration/staff_login.html"
    authentication_form = StaffLoginForm

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_staff:
            return redirect("dashboard")
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        url = self.get_redirect_url()
        return url or str(reverse_lazy("dashboard"))


def staff_register(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("dashboard")
    form = StaffRegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome to the team, {user.first_name}!")
        return redirect("dashboard")
    return render(request, "registration/staff_register.html", {"form": form})


@login_required
def profile(request):
    user_form = UserUpdateForm(request.POST or None, instance=request.user, prefix="u")
    profile_form = ProfileUpdateForm(request.POST or None, request.FILES or None, instance=request.user.profile, prefix="p")
    if request.method == "POST" and user_form.is_valid() and profile_form.is_valid():
        user_form.save()
        profile_form.save()
        messages.success(request, "Profile updated.")
        return redirect("profile")
    orders = request.user.orders.prefetch_related("items")[:3]
    return render(request, "profile.html", {"user_form": user_form, "profile_form": profile_form, "orders": orders})


@login_required
def orders(request):
    qs = request.user.orders.prefetch_related("items")
    page_obj = Paginator(qs, 5).get_page(request.GET.get("page"))
    return render(request, "orders.html", {"page_obj": page_obj})


@login_required
@require_POST
def reorder(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    cart, added, skipped = Cart(request), 0, 0
    for item in order.items.select_related("product"):
        if item.product and item.product.is_available:
            cart.add(item.product.pk, item.quantity)
            added += 1
        else:
            skipped += 1
    if added:
        messages.success(request, f"{added} item(s) from {order.number} added to your cart.")
    if skipped:
        messages.warning(request, f"{skipped} item(s) are no longer available and were skipped.")
    return redirect("cart" if added else "orders")


@login_required
@require_POST
def review_add(request):
    form = ReviewForm(request.POST)
    if form.is_valid():
        Review.objects.update_or_create(
            user=request.user, defaults={"rating": form.cleaned_data["rating"], "comment": form.cleaned_data["comment"]}
        )
        messages.success(request, "Thanks for your review!")
    else:
        messages.error(request, "Please choose a rating and write a short comment.")
    return redirect("home")


# ------------------------------------------------------------------ dashboard
@staff_required
def dashboard_home(request):
    products = Product.objects.all()
    order_qs = Order.objects.all()
    ctx = {
        "stats": [
            ("Menu items", products.count()),
            ("Available", products.filter(is_available=True).count()),
            ("Unavailable", products.filter(is_available=False).count()),
            ("Total orders", order_qs.count()),
            ("Pending orders", order_qs.filter(status=Order.PENDING).count()),
            ("Completed orders", order_qs.filter(status=Order.COMPLETED).count()),
        ],
        "recent": order_qs.prefetch_related("items")[:8],
        "special": products.filter(is_todays_special=True).first(),
    }
    return render(request, "dashboard/home.html", ctx)


@staff_required
def dashboard_products(request):
    qs = Product.objects.select_related("category")
    q = request.GET.get("q", "").strip()
    cat = request.GET.get("category", "")
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if cat:
        qs = qs.filter(category__slug=cat)
    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return render(request, "dashboard/products.html", {
        "page_obj": page_obj, "q": q, "active_category": cat, "querystring": params.urlencode()})


@staff_required
def product_create(request):
    form = ProductForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Product added.")
        return redirect("dashboard_products")
    return render(request, "dashboard/product_form.html", {"form": form, "title": "Add product"})


@staff_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"{product.name} updated.")
        return redirect("dashboard_products")
    return render(request, "dashboard/product_form.html", {"form": form, "title": f"Edit {product.name}", "product": product})


@staff_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        name = product.name
        product.delete()
        messages.success(request, f"{name} deleted.")
        return redirect("dashboard_products")
    return render(request, "dashboard/product_confirm_delete.html", {"product": product})


@staff_required
@require_POST
def product_toggle(request, pk):
    product = get_object_or_404(Product, pk=pk)
    product.is_available = not product.is_available
    product.save(update_fields=["is_available"])
    messages.success(request, f"{product.name} is now {'available' if product.is_available else 'unavailable'}.")
    nxt = request.POST.get("next", "")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return redirect(nxt)
    return redirect("dashboard_products")


@staff_required
@require_POST
def product_special(request, pk):
    product = get_object_or_404(Product, pk=pk)
    product.is_todays_special = True
    product.save()
    messages.success(request, f"{product.name} is now Today's Special.")
    return redirect("dashboard_products")


@staff_required
def dashboard_orders(request):
    status = request.GET.get("status", "")
    qs = Order.objects.prefetch_related("items")
    if status in dict(Order.STATUS_CHOICES):
        qs = qs.filter(status=status)
    page_obj = Paginator(qs, 12).get_page(request.GET.get("page"))
    return render(request, "dashboard/orders.html", {
        "page_obj": page_obj, "status": status, "statuses": Order.STATUS_CHOICES})


@staff_required
def dashboard_order_detail(request, pk):
    order = get_object_or_404(Order.objects.prefetch_related("items"), pk=pk)
    if request.method == "POST":
        new = request.POST.get("status")
        if new in dict(Order.STATUS_CHOICES):
            order.status = new
            order.save(update_fields=["status", "updated_at"])
            messages.success(request, f"{order.number} marked as {order.get_status_display()}.")
        else:
            messages.error(request, "Invalid status.")
        return redirect("dashboard_order_detail", pk=order.pk)
    return render(request, "dashboard/order_detail.html", {"order": order, "statuses": Order.STATUS_CHOICES})


MAX_PHOTO_BYTES = 5 * 1024 * 1024
PHOTO_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


@staff_required
def dashboard_photos(request):
    """Upload many real photos at once. Each file is matched to a menu item by its file name
    (e.g. cafe-latte.jpg -> Café Latte). See the table on the page for the exact names."""
    products = list(Product.objects.select_related("category"))
    by_slug = {p.slug: p for p in products}
    report = None
    if request.method == "POST":
        report = {"saved": [], "unmatched": [], "invalid": []}
        for f in request.FILES.getlist("photos"):
            stem, ext = Path(f.name).stem.lower().strip(), Path(f.name).suffix.lower()
            product = by_slug.get(stem)
            if ext not in PHOTO_EXTS:
                report["invalid"].append(f"{f.name} (use .jpg, .png or .webp)")
            elif f.size > MAX_PHOTO_BYTES:
                report["invalid"].append(f"{f.name} (larger than 5 MB)")
            elif not get_image_dimensions(f)[0]:
                report["invalid"].append(f"{f.name} (not a valid image)")
            elif product is None:
                report["unmatched"].append(f.name)
            else:
                f.seek(0)
                if product.image:
                    product.image.delete(save=False)
                product.image.save(f"{product.slug}{ext}", ContentFile(f.read()), save=True)
                report["saved"].append(product.name)
        if report["saved"]:
            messages.success(request, f"{len(report['saved'])} photo(s) updated.")
        elif not any(report.values()):
            messages.error(request, "Please choose at least one photo.")
    return render(request, "dashboard/photos.html", {"products": products, "report": report})
