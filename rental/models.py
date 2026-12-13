from django.db import models
from django.db.models import Q, F


class Customer(models.Model):
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    email = models.EmailField(unique=True)
    license_no = models.CharField(max_length=30, unique=True)

    def __str__(self):
        return self.name


class Car(models.Model):
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('rented', 'Rented'),
    ]
    make = models.CharField(max_length=50)
    model = models.CharField(max_length=50)
    plate_no = models.CharField(max_length=15, unique=True)
    daily_rate = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='available')

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(daily_rate__gt=0), name='car_rate_positive'),
        ]

    def __str__(self):
        return f"{self.make} {self.model}"


class Booking(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT)
    car = models.ForeignKey(Car, on_delete=models.PROTECT)
    start_date = models.DateField()
    end_date = models.DateField()
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('cancelled', 'Cancelled'),
    ]
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='active')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(end_date__gt=F('start_date')), name='booking_dates_valid'),
            models.CheckConstraint(condition=Q(total_amount__gt=0), name='booking_total_positive'),
        ]


class Payment(models.Model):
    METHOD_CHOICES = [
        ('cash', 'Cash'),
        ('card', 'Card'),
        ('online', 'Online'),
    ]
    booking = models.ForeignKey(Booking, on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=15, choices=METHOD_CHOICES)
    paid_at = models.DateTimeField(auto_now_add=True)
    STATUS_CHOICES = [
        ('paid', 'Paid'),
        ('refunded', 'Refunded'),
    ]
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='paid')
    card = models.ForeignKey('PaymentCard', null=True, blank=True, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name='payment_amount_positive'),
        ]

class PaymentCard(models.Model):
    card_number = models.CharField(max_length=16, unique=True)
    holder_name = models.CharField(max_length=100)
    balance = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(balance__gte=0), name='card_balance_non_negative'),
        ]

    def __str__(self):
        return f"{self.holder_name} ****{self.card_number[-4:]}"