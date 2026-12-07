"""The booking cart: the services a visitor has chosen, kept in their session until they confirm a booking."""
from .models import Service

SESSION_KEY = "ut_service_cart"
MAX_ITEMS = 12


class BookingCart:
    def __init__(self, request):
        self.session = request.session
        raw = self.session.get(SESSION_KEY, [])
        self._ids = [i for i in raw if isinstance(i, int)] if isinstance(raw, list) else []

    def _save(self):
        self.session[SESSION_KEY] = self._ids
        self.session.modified = True

    @property
    def ids(self):
        return list(self._ids)

    def __len__(self):
        return len(self._ids)

    def __contains__(self, pk):
        return pk in self._ids

    def add(self, service):
        """Returns False when the cart is full."""
        if service.pk in self._ids:
            return True
        if len(self._ids) >= MAX_ITEMS:
            return False
        self._ids.append(service.pk)
        self._save()
        return True

    def remove(self, service):
        if service.pk in self._ids:
            self._ids.remove(service.pk)
            self._save()

    def clear(self):
        if SESSION_KEY in self.session:
            del self.session[SESSION_KEY]

    def services(self):
        """Active services in the cart, in catalog order. Services that were switched off since are dropped."""
        found = list(Service.objects.filter(pk__in=self._ids, is_active=True).select_related("category"))
        if len(found) != len(self._ids):
            self._ids = [i for i in self._ids if any(s.pk == i for s in found)]
            self._save()
        return found
