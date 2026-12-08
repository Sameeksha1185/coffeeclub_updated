from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import LoginForm

urlpatterns = [
    path("", views.home, name="home"),
    path("menu/", views.menu, name="menu"),
    path("specials/", views.specials, name="specials"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("mood/<str:mood>/", views.mood_products, name="mood_products"),

    path("cart/", views.cart_view, name="cart"),
    path("cart/add/", views.cart_add, name="cart_add"),
    path("cart/update/", views.cart_update, name="cart_update"),
    path("cart/remove/", views.cart_remove, name="cart_remove"),
    path("checkout/", views.checkout, name="checkout"),
    path("order/<int:pk>/confirmation/", views.order_success, name="order_success"),

    path("accounts/login/", auth_views.LoginView.as_view(authentication_form=LoginForm, redirect_authenticated_user=True), name="login"),
    path("staff/login/", views.StaffLoginView.as_view(), name="staff_login"),
    path("staff/register/", views.staff_register, name="staff_register"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("accounts/register/", views.register, name="register"),
    path("accounts/profile/", views.profile, name="profile"),
    path("accounts/orders/", views.orders, name="orders"),
    path("accounts/orders/<int:pk>/reorder/", views.reorder, name="reorder"),
    path("reviews/add/", views.review_add, name="review_add"),

    path("staff/", views.dashboard_home, name="dashboard"),
    path("staff/products/", views.dashboard_products, name="dashboard_products"),
    path("staff/products/new/", views.product_create, name="product_create"),
    path("staff/products/<int:pk>/edit/", views.product_edit, name="product_edit"),
    path("staff/products/<int:pk>/delete/", views.product_delete, name="product_delete"),
    path("staff/products/<int:pk>/toggle/", views.product_toggle, name="product_toggle"),
    path("staff/products/<int:pk>/special/", views.product_special, name="product_special"),
    path("staff/photos/", views.dashboard_photos, name="dashboard_photos"),
    path("staff/orders/", views.dashboard_orders, name="dashboard_orders"),
    path("staff/orders/<int:pk>/", views.dashboard_order_detail, name="dashboard_order_detail"),
]
