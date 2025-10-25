from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from datetime import date, timedelta
from .models import CustomUser, SubscriptionPlan, VendorSubscription, UserSubscription, VendorMenuItem, DailyMenu, DailyOrder, DailyOrderItem, Payment
from .forms import CustomUserCreationForm, SubscriptionPlanForm, VendorMenuItemForm, DailyMenuForm, DailyOrderSelectionForm
from django.contrib.auth import login, authenticate, logout



# --- Helper functions for user_passes_test ---
def is_resident(user):
    return user.is_authenticated and user.user_type == 'resident'

def is_vendor(user):
    return user.is_authenticated and user.user_type == 'vendor'

def is_delivery_agent(user):
    return user.is_authenticated and user.user_type == 'delivery_agent'

def is_admin(user):
    return user.is_authenticated and user.is_staff and user.is_superuser

@login_required
def admin_subscription_plans_list(request):
    plans = SubscriptionPlan.objects.all().order_by('membership_fee')
    return render(request, 'food_delivery/admin_subscription_plans_list.html', {'plans': plans})

@login_required

def admin_subscription_plan_update(request, pk):
    plan = get_object_or_404(SubscriptionPlan, pk=pk)
    if request.method == 'POST':
        form = SubscriptionPlanForm(request.POST, instance=plan)
        if form.is_valid():
            form.save()
            messages.success(request, 'Subscription plan updated successfully!')
            return redirect('admin_subscription_plans_list')
    else:
        form = SubscriptionPlanForm(instance=plan)
    return render(request, 'food_delivery/admin_subscription_plan_form.html', {'form': form, 'title': 'Update Subscription Plan'})

@login_required
@user_passes_test(is_vendor)
def vendor_subscription_plans(request):
    """Vendor selects which subscription plans they want to serve"""
    all_plans = SubscriptionPlan.objects.filter(is_active=True)
    vendor_subscriptions = VendorSubscription.objects.filter(vendor=request.user)
    
    if request.method == 'POST':
        selected_plans = request.POST.getlist('subscription_plans')
        # Update vendor's subscription choices
        VendorSubscription.objects.filter(vendor=request.user).delete()
        for plan_id in selected_plans:
            plan = SubscriptionPlan.objects.get(id=plan_id)
            VendorSubscription.objects.create(vendor=request.user, subscription_plan=plan)
        
        messages.success(request, 'Subscription plans updated successfully!')
        return redirect('dashboard')
    
    context = {
        'all_plans': all_plans,
        'vendor_subscriptions': vendor_subscriptions,
    }
    return render(request, 'food_delivery/vendor_subscription_plans.html', context)

# --- General Views ---
def home_view(request):
    return render(request, 'food_delivery/home.html')

# --- Authentication Views (No Changes) ---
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

# --- Resident Specific Views ---

def subscription_plans_view(request):
    # This view displays available SubscriptionPlans for residents to choose from
    plans = SubscriptionPlan.objects.filter(is_active=True).order_by('membership_fee')
    
    # Check if user already has active subscription
    active_subscription = None
    if request.user.is_authenticated and request.user.user_type == 'resident':
        active_subscription = UserSubscription.objects.filter(
            user=request.user,
            status='active',
            end_date__gte=date.today(),
            is_paid=True
        ).first()
    
    context = {
        'plans': plans,
        'active_subscription': active_subscription
    }
    return render(request, 'food_delivery/subscription_plans.html', context)

@login_required
@user_passes_test(is_resident)
def subscribe_to_plan_view(request, plan_id):
    plan = get_object_or_404(SubscriptionPlan, id=plan_id, is_active=True)
    
    # Check if user already has active subscription
    active_subscription = UserSubscription.objects.filter(
        user=request.user,
        status='active',
        end_date__gte=date.today()
    ).first()
    
    if active_subscription:
        messages.warning(request, f'You already have an active {active_subscription.subscription_plan.name} subscription.')
        return redirect('subscription_plans')

    if request.method == 'POST':
        # Create subscription
        start_date = date.today()
        end_date = start_date + timedelta(days=plan.duration_days)
        
        user_subscription = UserSubscription.objects.create(
            user=request.user,
            subscription_plan=plan,
            start_date=start_date,
            end_date=end_date,
            is_paid=True,  # For demo, mark as paid
            status='active'
        )

        # Create payment record
        Payment.objects.create(
            user=request.user,
            user_subscription=user_subscription,
            amount=plan.membership_fee,
            is_successful=True
        )

        messages.success(request, f'Successfully subscribed to {plan.name}! You can now order meals.')
        return redirect('dashboard')

    context = {'plan': plan}
    return render(request, 'food_delivery/subscribe_to_plan.html', context)

@login_required

def admin_subscription_plan_create(request):
    if request.method == 'POST':
        form = SubscriptionPlanForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Subscription plan created successfully!')
            return redirect('admin_subscription_plans_list')
    else:
        form = SubscriptionPlanForm()
    return render(request, 'food_delivery/admin_subscription_plan_form.html', {'form': form, 'title': 'Create Subscription Plan'})

@login_required
@user_passes_test(is_resident)
def resident_daily_order_select(request, meal_type=None, order_date_str=None):
    # Get user's active subscription
    user_subscription = UserSubscription.objects.filter(
        user=request.user,
        status='active',
        end_date__gte=date.today(),
        is_paid=True
    ).first()

    if not user_subscription:
        messages.warning(request, "You need an active subscription to place orders.")
        return redirect('subscription_plans')

    # Determine date for ordering (default to today)
    order_date = date.today()
    if order_date_str:
        try:
            order_date = date.fromisoformat(order_date_str)
        except ValueError:
            messages.error(request, "Invalid date format.")
            return redirect('resident_daily_order_select')

    # Get all daily menus for user's subscription plan for the selected date
    daily_menus = DailyMenu.objects.filter(
        subscription_plan=user_subscription.subscription_plan,
        menu_date=order_date,
        is_active=True
    ).select_related('vendor', 'subscription_plan').prefetch_related('available_items')

    # Get unique meal types from available daily menus
    available_meal_types = set()
    for menu in daily_menus:
        available_meal_types.add(menu.meal_type)

    # Determine which meal type to display
    selected_meal_type = meal_type
    if not selected_meal_type and available_meal_types:
        selected_meal_type = list(available_meal_types)[0]  # Default to first available

    # Get daily menu for selected meal type
    daily_menu = None
    if selected_meal_type:
        daily_menu = DailyMenu.objects.filter(
            subscription_plan=user_subscription.subscription_plan,
            menu_date=order_date,
            meal_type=selected_meal_type,
            is_active=True
        ).first()

    form = None
    existing_daily_order = None
    
    if daily_menu:
        # Check if an order already exists for this user, date, and meal type
        existing_daily_order = DailyOrder.objects.filter(
            user=request.user,
            order_date=order_date,
            meal_type=selected_meal_type,
            subscription_plan=user_subscription.subscription_plan
        ).first()

        if existing_daily_order and existing_daily_order.status not in ['submitted', 'prepared']:
            messages.info(request, f"You have already placed and confirmed your {selected_meal_type} order for {order_date}. Status: {existing_daily_order.get_status_display()}.")
            form = None  # Don't show form if order is beyond editable state
        else:
            if request.method == 'POST':
                form = DailyOrderSelectionForm(request.POST, daily_menu=daily_menu)
                if form.is_valid():
                    if existing_daily_order:
                        # Update existing order
                        daily_order = existing_daily_order
                        daily_order.status = 'submitted'  # Reset status if re-submitting
                        daily_order.save()
                        daily_order.items.all().delete()  # Clear old items
                    else:
                        # Create new daily order
                        daily_order = DailyOrder.objects.create(
                            user=request.user,
                            user_subscription=user_subscription,
                            subscription_plan=user_subscription.subscription_plan,
                            order_date=order_date,
                            meal_type=selected_meal_type,
                            status='submitted'
                        )

                    # Add order items
                    for item in daily_menu.available_items.all():
                        quantity = form.cleaned_data.get(f'quantity_{item.id}', 0)
                        price_at_order_time = form.cleaned_data.get(f'price_{item.id}', item.price)
                        if quantity > 0:
                            DailyOrderItem.objects.create(
                                daily_order=daily_order,
                                menu_item=item,
                                quantity=quantity,
                                price_at_order_time=price_at_order_time
                            )
                    
                    messages.success(request, f"Your {selected_meal_type} order for {order_date} has been placed!")
                    return redirect('dashboard')
                else:
                    messages.error(request, "Please correct the errors in your selection.")
            else:
                # GET request - initialize form
                initial_data = {}
                if existing_daily_order:
                    # Pre-fill form if order already exists
                    for order_item in existing_daily_order.items.all():
                        initial_data[f'quantity_{order_item.menu_item.id}'] = order_item.quantity
                form = DailyOrderSelectionForm(daily_menu=daily_menu, initial=initial_data)
    else:
        if selected_meal_type:
            messages.info(request, f"No menu available for {selected_meal_type} on {order_date}. Please check later or select another meal type.")
        else:
            messages.info(request, f"No menus available for {order_date}. Please check back later.")

    context = {
        'user_subscription': user_subscription,
        'order_date': order_date,
        'available_meal_types': available_meal_types,
        'selected_meal_type': selected_meal_type,
        'daily_menu': daily_menu,
        'form': form,
        'existing_daily_order': existing_daily_order,
        'daily_menus': daily_menus
    }
    return render(request, 'food_delivery/resident_daily_order_select.html', context)


# --- Vendor Specific Views ---

@login_required
@user_passes_test(is_vendor)
def vendor_menu_item_list(request):
    # Vendor lists and can add/edit their individual menu items
    menu_items = VendorMenuItem.objects.filter(vendor=request.user).order_by('meal_type', 'name')
    return render(request, 'food_delivery/vendor_menu_item_list.html', {'menu_items': menu_items})

@login_required
@user_passes_test(is_vendor)
def vendor_menu_item_create(request):
    if request.method == 'POST':
        form = VendorMenuItemForm(request.POST, request.FILES)
        if form.is_valid():
            menu_item = form.save(commit=False)
            menu_item.vendor = request.user
            menu_item.save()
            messages.success(request, f'"{menu_item.name}" added to your menu items.')
            return redirect('vendor_menu_item_list')
        else:
            messages.error(request, 'Failed to add menu item. Please correct errors.')
    else:
        form = VendorMenuItemForm()
    return render(request, 'food_delivery/vendor_menu_item_form.html', {'form': form, 'title': 'Add New Menu Item'})

@login_required
@user_passes_test(is_vendor)
def vendor_menu_item_update(request, pk):
    menu_item = get_object_or_404(VendorMenuItem, pk=pk, vendor=request.user)
    if request.method == 'POST':
        form = VendorMenuItemForm(request.POST, request.FILES, instance=menu_item)
        if form.is_valid():
            form.save()
            messages.success(request, f'"{menu_item.name}" updated.')
            return redirect('vendor_menu_item_list')
        else:
            messages.error(request, 'Failed to update menu item. Please correct errors.')
    else:
        form = VendorMenuItemForm(instance=menu_item)
    return render(request, 'food_delivery/vendor_menu_item_form.html', {'form': form, 'title': 'Edit Menu Item'})

@login_required
@user_passes_test(is_vendor)
def vendor_daily_menu_create_update(request, menu_date_str=None, meal_type_id=None):
    # Vendor creates or updates their DailyMenu for a specific date and meal type
    menu_date = date.today()
    if menu_date_str:
        try:
            menu_date = date.fromisoformat(menu_date_str)
        except ValueError:
            messages.error(request, "Invalid date format.")
            return redirect('vendor_daily_menu_create_update')

    meal_type = None
    if meal_type_id:
        meal_type = get_object_or_404(MealType, id=meal_type_id)
    
    # Get existing DailyMenu if it exists for this vendor, date, and meal type
    instance = None
    if meal_type:
        instance = DailyMenu.objects.filter(vendor=request.user, menu_date=menu_date, meal_type=meal_type).first()

    if request.method == 'POST':
        form = DailyMenuForm(request.POST, instance=instance, vendor=request.user)
        if form.is_valid():
            daily_menu = form.save(commit=False)
            daily_menu.vendor = request.user
            if not instance: # If creating new, assign meal_type (if not from URL)
                 daily_menu.meal_type = form.cleaned_data['meal_type'] # Ensure meal type from form is used
            daily_menu.save()
            form.save_m2m() # Save ManyToMany relationships (available_items)
            messages.success(request, f'Daily Menu for {daily_menu.meal_type.name} on {daily_menu.menu_date} updated.')
            return redirect('dashboard')
        else:
            messages.error(request, 'Failed to update Daily Menu. Please correct errors.')
    else:
        initial_data = {'menu_date': menu_date}
        if meal_type:
            initial_data['meal_type'] = meal_type.id
        form = DailyMenuForm(instance=instance, vendor=request.user, initial=initial_data)

    context = {
        'form': form,
        'title': 'Create/Update Daily Menu',
        'menu_date': menu_date,
        'meal_type': meal_type,
        'all_meal_types': MealType.objects.all(), # For navigation
    }
    return render(request, 'food_delivery/vendor_daily_menu_form.html', context)


@login_required
@user_passes_test(is_vendor)
def vendor_update_daily_order_status(request, order_id):
    order = get_object_or_404(DailyOrder, id=order_id, user_subscription__plan__meal_types_included__in=request.user.daily_menus.filter(daily_order__id=order_id).values_list('meal_type__id', flat=True))
    # Above line needs refinement for specific vendor matching, a simpler approach for now:
    # Ensure this order contains items provided by this vendor.
    # We can fetch items of the order and check if any item is from this vendor
    order_items_from_this_vendor = DailyOrderItem.objects.filter(
        daily_order=order,
        menu_item__vendor=request.user
    ).exists()

    if not order_items_from_this_vendor:
        messages.error(request, "You are not authorized to update this order.")
        return redirect('dashboard')

    if request.method == 'POST':
        form = VendorUpdateDailyOrderStatusForm(request.POST, instance=order)
        if form.is_valid():
            form.save()
            messages.success(request, f"Daily Order {order.id} status updated to {order.get_status_display()}.")
            return redirect('dashboard')
        else:
            messages.error(request, "Failed to update daily order status.")
    else:
        form = VendorUpdateDailyOrderStatusForm(instance=order)

    context = {
        'order': order,
        'form': form,
        'order_items': order.items.filter(menu_item__vendor=request.user),
    }
    return render(request, 'food_delivery/vendor_update_daily_order_status.html', context)


# --- Delivery Agent Specific Views ---
@login_required
@user_passes_test(is_delivery_agent)
def delivery_agent_update_daily_order_status(request, order_id):
    order = get_object_or_404(DailyOrder, id=order_id, delivery_agent=request.user)

    if request.method == 'POST':
        form = DeliveryAgentUpdateDailyOrderStatusForm(request.POST, instance=order)
        if form.is_valid():
            new_status = form.cleaned_data['status']
            if new_status == 'out_for_delivery' and not order.assigned_time:
                order.assigned_time = timezone.now()
            elif new_status == 'delivered' and not order.delivered_time:
                order.delivered_time = timezone.now()
            order.save()
            messages.success(request, f"Daily Order {order.id} status updated to {order.get_status_display()}.")
            return redirect('dashboard')
        else:
            messages.error(request, "Failed to update delivery status.")
    else:
        form = DeliveryAgentUpdateDailyOrderStatusForm(instance=order)

    context = {
        'order': order,
        'form': form,
        'order_items': order.items.all(),
    }
    return render(request, 'food_delivery/delivery_agent_update_daily_order_status.html', context)


# --- Admin Specific Views ---
@login_required

def admin_pending_daily_orders_view(request):
    today = date.today()
    pending_orders = DailyOrder.objects.filter(
        order_date__gte=today
    ).exclude(status__in=['delivered', 'cancelled']).order_by('order_date', 'meal_type', 'status')

    context = {
        'pending_orders': pending_orders
    }
    return render(request, 'food_delivery/admin_pending_daily_orders.html', context)

@login_required

def admin_assign_delivery_agent_to_daily_order(request, order_id):
    order = get_object_or_404(DailyOrder, id=order_id)

    if request.method == 'POST':
        form = AdminAssignDeliveryAgentForm(request.POST, instance=order)
        if form.is_valid():
            order = form.save(commit=False)
            if order.delivery_agent and not order.assigned_time:
                order.assigned_time = timezone.now()
            elif not order.delivery_agent:
                order.assigned_time = None
            order.save()
            messages.success(request, f"Delivery agent assigned for Daily Order {order.id}.")
            return redirect('admin_pending_daily_orders')
        else:
            messages.error(request, "Failed to assign delivery agent.")
    else:
        form = AdminAssignDeliveryAgentForm(instance=order)

    context = {
        'order': order,
        'form': form,
        'order_items': order.items.all(),
    }
    return render(request, 'food_delivery/admin_assign_delivery_agent_to_daily_order.html', context)


# --- Dashboard View (Updated for New Models) ---
@login_required
def dashboard_view(request):
    context = {}
    if request.user.user_type == 'resident':
        # Get active/upcoming UserSubscriptions
        context['user_subscriptions'] = UserSubscription.objects.filter(
            user=request.user,
            end_date__gte=date.today()
        ).order_by('-start_date')

        # Get upcoming DailyOrders (e.g., for the next 7 days)
        context['upcoming_daily_orders'] = DailyOrder.objects.filter(
            user=request.user,
            order_date__gte=date.today()
        ).order_by('order_date', 'meal_type')

        # Get recent Payments for subscriptions
        context['payments'] = Payment.objects.filter(user=request.user).order_by('-payment_date')

    elif request.user.user_type == 'vendor':
        # Vendor sees their meal items
        context['vendor_menu_items'] = VendorMenuItem.objects.filter(vendor=request.user, is_available=True).order_by('meal_type', 'name')
        
        # Vendor sees their daily menus
        context['vendor_daily_menus'] = DailyMenu.objects.filter(vendor=request.user, menu_date__gte=date.today()).order_by('menu_date', 'meal_type')

        # Vendor sees DailyOrders that include their items, for today and future, excluding delivered/cancelled
        # This is a bit complex. We need orders that contain items from *this vendor*
        context['vendor_daily_orders_to_prepare'] = DailyOrder.objects.filter(
            order_date__gte=date.today(),
            status__in=['submitted', 'prepared'],
            items__menu_item__vendor=request.user
        ).distinct().order_by('order_date', 'meal_type')
        
    elif request.user.user_type == 'delivery_agent':
        # Delivery agent sees DailyOrders assigned to them for today or future
        context['assigned_daily_orders'] = DailyOrder.objects.filter(
            delivery_agent=request.user,
            order_date__gte=date.today()
        ).exclude(status__in=['delivered', 'cancelled']).order_by('order_date', 'status')

    elif request.user.user_type == 'admin':
        context['total_active_subscriptions'] = UserSubscription.objects.filter(status='active', end_date__gte=date.today()).count()
        context['pending_daily_orders_today'] = DailyOrder.objects.filter(order_date=date.today(), status__in=['submitted', 'prepared']).count()
        context['vendors_count'] = CustomUser.objects.filter(user_type='vendor').count()
        context['delivery_agents_count'] = CustomUser.objects.filter(user_type='delivery_agent').count()

    return render(request, 'food_delivery/dashboard.html', context)