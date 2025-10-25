from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from .models import MealPlan, Subscription, Order, Payment, CustomUser
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from .forms import CustomUserCreationForm, SubscribeForm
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
        context['subscriptions'] = Subscription.objects.filter(
            user=request.user,
            end_date__gte=date.today()
        ).order_by('-start_date')

        context['upcoming_orders'] = Order.objects.filter(
            user=request.user,
            order_date__gte=date.today(),
            order_date__lte=date.today() + timedelta(days=7)
        ).order_by('order_date')

        context['payments'] = Payment.objects.filter(user=request.user).order_by('-payment_date')

    return render(request, 'food_delivery/dashboard.html', context)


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
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'food_delivery/login.html')

@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('home')

def is_resident(user):
    return user.is_authenticated and user.user_type == 'resident'

@login_required
@user_passes_test(is_resident)
def subscribe_view(request, meal_plan_id):
    meal_plan = get_object_or_404(MealPlan, id=meal_plan_id)

    if request.method == 'POST':
        form = SubscribeForm(request.POST)
        if form.is_valid():
            duration_days = form.cleaned_data['duration_days']
            start_date = date.today()
            end_date = start_date + timedelta(days=duration_days - 1) 

            total_price = meal_plan.price_per_day * duration_days


            new_subscription = Subscription.objects.create(
                user=request.user,
                meal_plan=meal_plan,
                start_date=start_date,
                end_date=end_date,
                total_price=total_price,
                is_paid=True,
                status='active'
            )

    
            Payment.objects.create(
                user=request.user,
                subscription=new_subscription,
                amount=total_price,
                is_successful=True
            )

            messages.success(request, f'Successfully subscribed to {meal_plan.name} for {duration_days} days!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Please correct the errors in the form.')
    else:
        form = SubscribeForm()

    context = {
        'meal_plan': meal_plan,
        'form': form,
    }
    return render(request, 'food_delivery/subscribe.html', context)

@login_required
def dashboard_view(request):
    context = {}
    if request.user.user_type == 'resident':
        context['subscriptions'] = Subscription.objects.filter(
            user=request.user,
            end_date__gte=date.today()
        ).order_by('-start_date')

        context['upcoming_orders'] = Order.objects.filter(
            user=request.user,
            order_date__gte=date.today()
        ).order_by('order_date')

        context['payments'] = Payment.objects.filter(user=request.user).order_by('-payment_date')

    elif request.user.user_type == 'vendor':
        context['vendor_orders'] = Order.objects.filter(
            meal_plan__vendor=request.user,
            order_date__gte=date.today()
        ).exclude(status='delivered').order_by('order_date', 'meal_plan__meal_type')
        context['meal_plans_provided'] = MealPlan.objects.filter(vendor=request.user, is_active=True)

    elif request.user.user_type == 'delivery_agent':
        context['assigned_deliveries'] = Order.objects.filter(
            delivery_agent=request.user,
            order_date__gte=date.today()
        ).exclude(status='delivered').order_by('order_date', 'status')

    elif request.user.user_type == 'admin':
        context['total_active_subscriptions'] = Subscription.objects.filter(status='active', end_date__gte=date.today()).count()
        context['pending_orders_today'] = Order.objects.filter(order_date=date.today(), status='pending').count()
        context['meals_prepared_today'] = Order.objects.filter(order_date=date.today(), status='prepared').count()
        context['vendors_count'] = CustomUser.objects.filter(user_type='vendor').count()
        context['delivery_agents_count'] = CustomUser.objects.filter(user_type='delivery_agent').count()

    return render(request, 'food_delivery/dashboard.html', context)