"""Session-backed shopping cart. Prices always come from the database."""
from decimal import Decimal

from .models import Product

MAX_QTY = 20


class Cart:
    KEY = "cart"

    def __init__(self, request):
        self.session = request.session
        self.data = self.session.get(self.KEY, {})

    def _save(self):
        self.session[self.KEY] = self.data
        self.session.modified = True

    def add(self, product_id, qty=1):
        pid = str(product_id)
        self.data[pid] = min(MAX_QTY, self.data.get(pid, 0) + qty)
        self._save()

    def set(self, product_id, qty):
        pid = str(product_id)
        if qty <= 0:
            self.data.pop(pid, None)
        elif pid in self.data:
            self.data[pid] = min(MAX_QTY, qty)
        self._save()

    def remove(self, product_id):
        self.data.pop(str(product_id), None)
        self._save()

    def clear(self):
        self.data = {}
        self._save()

    def count(self):
        return sum(self.data.values())

    def lines(self):
        """Cart lines for products that still exist and are available (stale ones are pruned)."""
        ids = [int(k) for k in self.data]
        products = Product.objects.filter(pk__in=ids, is_available=True).select_related("category")
        lines = []
        for p in products:
            qty = self.data[str(p.pk)]
            lines.append({"product": p, "quantity": qty, "total": p.price * qty})
        if len(lines) != len(self.data):
            valid = {str(l["product"].pk) for l in lines}
            self.data = {k: v for k, v in self.data.items() if k in valid}
            self._save()
        return lines

    def subtotal(self):
        return sum((l["total"] for l in self.lines()), Decimal("0"))
