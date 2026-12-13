from django.urls import path
from . import views

urlpatterns = [
    path('', views.car_list, name='car_list'),
    path('book/confirm/', views.confirm_booking, name='confirm_booking'),
    path('book/<int:car_id>/', views.book_car, name='book_car'),
    path('booking/<int:booking_id>/success/', views.booking_success, name='booking_success'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('booking/<int:booking_id>/cancel/', views.cancel_booking, name='cancel_booking'),
]