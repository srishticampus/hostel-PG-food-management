from django.db import models
from django.contrib.auth.models import AbstractUser
from datetime import date

class CustomUser(AbstractUser):
    USER_TYPE_CHOICES = (
        ("admin", "Admin"),
        ("resident", "Resident"),
        ("vendor", "Vendor"),
        ("delivery_agent", "Delivery Agent"),
    )
    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES, default="resident")
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.username

class SubscriptionPlan(models.Model):
    PLAN_LEVEL_CHOICES = (
        ("basic", "Basic"),
        ("standard", "Standard"),
        ("premium", "Premium"),
        ("elite", "Elite"),
    )
    name = models.CharField(max_length=100)
    level = models.CharField(max_length=20, choices=PLAN_LEVEL_CHOICES, default="basic")
    description = models.TextField(blank=True)
    membership_fee = models.DecimalField(max_digits=8, decimal_places=2, help_text="One-time membership fee", null=True, blank=True)
    duration_days = models.IntegerField(
        help_text="Duration of the plan in days (e.g., 30 for monthly)"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)

    class Meta:
        ordering = ['membership_fee']

    def __str__(self):
        return f"{self.name} (₹{self.membership_fee})"

class VendorSubscription(models.Model):
    """Which subscription plans a vendor wants to serve"""
    vendor = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'user_type': 'vendor'})
    subscription_plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE, null=True, blank=True, default='basic')
    is_active = models.BooleanField(default=True)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('vendor', 'subscription_plan')

    def __str__(self):
        return f"{self.vendor.username} - {self.subscription_plan.name}"

class VendorMenuItem(models.Model):
    MEAL_TYPE_CHOICES = (
        ("breakfast", "Breakfast"),
        ("lunch", "Lunch"),
        ("snacks", "Snacks"),
        ("dinner", "Dinner"),
    )
    vendor = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'user_type': 'vendor'})
    subscription_plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE, help_text="Which subscription plan this item belongs to", blank=True, null=True)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=6, decimal_places=2)
    meal_type = models.CharField(max_length=20, choices=MEAL_TYPE_CHOICES)
    image = models.ImageField(upload_to='menu_items/', blank=True, null=True)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True, blank=True, null=True)

    class Meta:
        ordering = ['subscription_plan', 'meal_type', 'name']

    def __str__(self):
        return f"{self.name} - {self.subscription_plan.name}"

class UserSubscription(models.Model):
    STATUS_CHOICES = (
        ("active", "Active"),
        ("expired", "Expired"),
        ("cancelled", "Cancelled"),
    )
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'user_type': 'resident'}, related_name='user_subscriptions')
    subscription_plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")
    is_paid = models.BooleanField(default=False)
    subscribed_on = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.subscription_plan.name}"

class DailyMenu(models.Model):
    vendor = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'user_type': 'vendor'})
    subscription_plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE, null=True, blank=True)
    menu_date = models.DateField(default=date.today)
    meal_type = models.CharField(max_length=20, choices=VendorMenuItem.MEAL_TYPE_CHOICES)
    available_items = models.ManyToManyField(VendorMenuItem)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('vendor', 'subscription_plan', 'menu_date', 'meal_type')
        ordering = ['menu_date', 'meal_type']

    def __str__(self):
        return f"{self.vendor.username} - {self.subscription_plan.name} - {self.meal_type} - {self.menu_date}"

class DailyOrder(models.Model):
    ORDER_STATUS_CHOICES = (
        ("submitted", "Submitted"),
        ("prepared", "Prepared"),
        ("out_for_delivery", "Out for Delivery"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    )
    user = models.ForeignKey(
        CustomUser, 
        on_delete=models.CASCADE, 
        limit_choices_to={'user_type': 'resident'},
        related_name='resident_orders'  # FIX: Added unique related_name
    )
    user_subscription = models.ForeignKey(UserSubscription, on_delete=models.CASCADE)
    subscription_plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE, null=True, blank=True)
    order_date = models.DateField(default=date.today)
    meal_type = models.CharField(max_length=20, choices=VendorMenuItem.MEAL_TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=ORDER_STATUS_CHOICES, default="submitted")
    delivery_agent = models.ForeignKey(
        CustomUser, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        limit_choices_to={'user_type': 'delivery_agent'},
        related_name='assigned_deliveries'  # FIX: Added unique related_name
    )
    assigned_time = models.DateTimeField(null=True, blank=True)
    delivered_time = models.DateTimeField(null=True, blank=True)
    ordered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'order_date', 'meal_type')
        ordering = ['-order_date', 'meal_type']

    def __str__(self):
        return f"{self.user.username} - {self.subscription_plan.name} - {self.meal_type}"

class DailyOrderItem(models.Model):
    daily_order = models.ForeignKey(DailyOrder, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(VendorMenuItem, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price_at_order_time = models.DecimalField(max_digits=6, decimal_places=2)

    class Meta:
        unique_together = ('daily_order', 'menu_item')

    def __str__(self):
        return f"{self.quantity}x {self.menu_item.name}"

class Payment(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='payments')
    user_subscription = models.ForeignKey(UserSubscription, on_delete=models.SET_NULL, null=True, blank=True, related_name='payments_for_subscription')
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    payment_date = models.DateTimeField(auto_now_add=True)
    is_successful = models.BooleanField(default=False)

    def __str__(self):
        return f"Payment of ₹{self.amount} by {self.user.username}"