# food_delivery/views.py
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from .models import MealPlan, Subscription, Order, Payment, CustomUser
from .forms import CustomUserCreationForm # We'll create this form next
from datetime import date, timedelta

def home_view(request):
    return render(request, 'food_delivery/home.html')

def meal_plans_view(request):
    meal_plans = MealPlan.objects.filter(is_active=True).order_by('meal_type', 'name')
    return render(request, 'food_delivery/meal_plans.html', {'meal_plans': meal_plans})

@login_required
def dashboard_view(request):
    context = {}
    if request.user.user_type == 'resident':
        # Get active/upcoming subscriptions for the resident
        context['subscriptions'] = Subscription.objects.filter(
            user=request.user,
            end_date__gte=date.today()
        ).order_by('-start_date')

        # Get upcoming orders (e.g., for the next 7 days)
        context['upcoming_orders'] = Order.objects.filter(
            user=request.user,
            order_date__gte=date.today(),
            order_date__lte=date.today() + timedelta(days=7)
        ).order_by('order_date')

        # Get recent payments
        context['payments'] = Payment.objects.filter(user=request.user).order_by('-payment_date')

    # Add logic for vendor/delivery_agent dashboards later if time permits
    return render(request, 'food_delivery/dashboard.html', context)

# --- Authentication Views (Simplified for project) ---

def register_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, 'Registration successful. Please log in.')
            return redirect('login')
    else:
        form = CustomUserCreationForm()
    return render(request, 'food_delivery/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('dashboard') # Redirect to dashboard after login
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'food_delivery/login.html')

@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('home')