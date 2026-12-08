from django.urls import path
from . import views

urlpatterns = [
    path("", views.service_list, name="services"),
    path("book/", views.book_service, name="book_service"),
    path("book/done/", views.book_done, name="book_done"),
    path("my-bookings/", views.my_bookings, name="my_bookings"),
    path("cart/add/<slug:slug>/", views.cart_add, name="cart_add"),
    path("cart/remove/<slug:slug>/", views.cart_remove, name="cart_remove"),
    path("cart/clear/", views.cart_clear, name="cart_clear"),
    path("<slug:slug>/", views.service_detail, name="service_detail"),
]
