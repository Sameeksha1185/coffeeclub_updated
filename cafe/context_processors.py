from django.conf import settings

from .cart import Cart
from .models import Category


def site(request):
    return {
        "nav_categories": Category.objects.all(),
        "cart_count": Cart(request).count(),
        "CAFE": settings.CAFE,
    }
