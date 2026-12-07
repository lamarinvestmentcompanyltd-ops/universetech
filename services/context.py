from .cart import BookingCart


def booking_cart(request):
    """Makes the number of chosen services available to every page (shown as a badge in the menu)."""
    if not hasattr(request, "session"):
        return {"cart_count": 0}
    return {"cart_count": len(BookingCart(request))}
