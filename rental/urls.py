from django.urls import path
from . import views

urlpatterns = [
    path('', views.car_list, name='car_list'),
    path('book/<int:car_id>/', views.book_car, name='book_car'),
]