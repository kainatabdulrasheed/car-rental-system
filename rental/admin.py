from django.contrib import admin
from .models import Customer, Car, Booking, Payment, PaymentCard

admin.site.register(Customer)
admin.site.register(Car)
admin.site.register(Booking)
admin.site.register(Payment)
admin.site.register(PaymentCard)