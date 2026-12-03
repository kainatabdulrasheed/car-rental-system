from django.shortcuts import render
from .models import Car
from datetime import datetime
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from .models import Car
import re

def car_list(request):
    cars = Car.objects.all()
    return render(request, 'rental/car_list.html', {'cars': cars})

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