from django.shortcuts import render
from .models import Car
from datetime import datetime, date
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from .models import Car, Customer, Booking, Payment, PaymentCard
import re
from decimal import Decimal, InvalidOperation
from django.db import transaction, IntegrityError

def car_list(request):
    cars = Car.objects.all().order_by('make', 'model')

    selected_brands = request.GET.getlist('brand')
    price = request.GET.get('price', '')
    availability = request.GET.get('availability', '')

    if selected_brands:
        cars = cars.filter(make__in=selected_brands)

    if price:
        try:
            low, high = price.split('-')
            cars = cars.filter(daily_rate__gte=Decimal(low))
            if high:
                cars = cars.filter(daily_rate__lt=Decimal(high))
        except (ValueError, InvalidOperation):
            pass

    if availability == 'available':
        cars = cars.filter(status='available')

    brands = Car.objects.values_list('make', flat=True).distinct().order_by('make')
    active_filters = len(selected_brands) + (1 if price else 0) + (1 if availability else 0)

    return render(request, 'rental/car_list.html', {
        'cars': cars,
        'brands': brands,
        'selected_brands': selected_brands,
        'price': price,
        'availability': availability,
        'active_filters': active_filters,
    })

def book_car(request, car_id):
    car = get_object_or_404(Car, id=car_id)

    if car.status != 'available':
        messages.error(request, 'This car is not available.')
        return redirect('car_list')

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        phone = re.sub(r'[\s-]', '', request.POST.get('phone', '').strip())
        email = request.POST.get('email', '').strip()
        license_no = request.POST.get('license_no', '').strip()
        start = datetime.strptime(request.POST.get('start_date'), '%Y-%m-%d').date()
        end = datetime.strptime(request.POST.get('end_date'), '%Y-%m-%d').date()
        days = (end - start).days

        if not re.fullmatch(r'03\d{9}', phone):
            messages.error(request, 'Enter a valid 11-digit phone number (e.g. 03001234567).')
            return render(request, 'rental/book.html', {'car': car, 'form': request.POST})

        if len(license_no) < 5:
            messages.error(request, 'Enter a valid driving license number.')
            return render(request, 'rental/book.html', {'car': car, 'form': request.POST})


        if days <= 0:
            messages.error(request, 'End date must be after start date.')
            return render(request, 'rental/book.html', {'car': car, 'form': request.POST})

        total = days * car.daily_rate

        request.session['booking'] = {
            'car_id': car.id,
            'name': name, 'phone': phone,
            'email': email, 'license_no': license_no,
            'start': start.isoformat(), 'end': end.isoformat(),
            'total': str(total),
        }

        return render(request, 'rental/booking_summary.html', {
            'car': car,
            'customer': {'name': name, 'phone': phone, 'email': email, 'license_no': license_no},
            'start': start, 'end': end, 'days': days, 'total': total,
        })

    return render(request, 'rental/book.html', {'car': car})

def confirm_booking(request):
    if request.method != 'POST':
        return redirect('car_list')

    data = request.session.get('booking')
    if not data:
        messages.error(request, 'Session expired. Please start again.')
        return redirect('car_list')

    method = request.POST.get('method')
    if method not in ('cash', 'card', 'online'):
        messages.error(request, 'Please select a payment method.')
        return redirect('car_list')

    card_number = re.sub(r'\s', '', request.POST.get('card_number', ''))
    if method == 'card' and not re.fullmatch(r'\d{16}', card_number):
        messages.error(request, 'Enter a valid 16-digit card number.')
        return redirect('car_list')

    try:
        with transaction.atomic():
            car = Car.objects.select_for_update().get(id=data['car_id'])
            if car.status != 'available':
                raise ValueError('Sorry, this car is no longer available.')

            customer, created = Customer.objects.get_or_create(
                license_no=data['license_no'],
                defaults={
                    'name': data['name'],
                    'phone': data['phone'],
                    'email': data['email'],
                },
            )
            if not created and customer.name.strip().lower() != data['name'].lower():
                raise ValueError('This license number is already registered under a different name.')

            booking = Booking.objects.create(
                customer=customer,
                car=car,
                start_date=date.fromisoformat(data['start']),
                end_date=date.fromisoformat(data['end']),
                total_amount=Decimal(data['total']),
            )

            car.status = 'rented'
            car.save(update_fields=['status'])

            if method == 'card':
                card = PaymentCard.objects.select_for_update().filter(card_number=card_number).first()
                if card is None:
                    raise ValueError('Payment declined: card not found.')
                card.balance -= booking.total_amount
                card.save(update_fields=['balance'])

            Payment.objects.create(
                booking=booking,
                amount=booking.total_amount,
                method=method,
            )
    except ValueError as e:
        messages.error(request, str(e))
        return redirect('car_list')
    except IntegrityError as e:
        if 'card_balance_non_negative' in str(e):
            messages.error(request, 'Payment failed: insufficient card balance. Nothing was saved. Please try again.')
        else:
            messages.error(request, 'Something went wrong. Please try again.')
        return redirect('car_list')

    del request.session['booking']
    return redirect('booking_success', booking_id=booking.id)

def booking_success(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    payment = booking.payment_set.first()
    return render(request, 'rental/booking_success.html', {
        'booking': booking, 'payment': payment,
    })

def my_bookings(request):
    bookings = None
    if request.method == 'POST':
        license_no = request.POST.get('license_no', '').strip()
        phone = re.sub(r'[\s-]', '', request.POST.get('phone', '').strip())
        customer = Customer.objects.filter(license_no=license_no, phone=phone).first()
        if customer:
            bookings = Booking.objects.filter(customer=customer).select_related('car').order_by('-id')
        else:
            messages.error(request, 'No customer found with these details.')
    return render(request, 'rental/my_bookings.html', {'bookings': bookings})