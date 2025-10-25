from django.db import models
from django.contrib.auth.models import AbstractUser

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

class MealPlan(models.Model):
    MEAL_TYPE_CHOICES = (
        ("breakfast", "Breakfast"),
        ("lunch", "Lunch"),
        ("snacks", "Snacks"),
        ("dinner", "Dinner"),
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    meal_type = models.CharField(max_length=20, choices=MEAL_TYPE_CHOICES)
    price_per_day = models.DecimalField(max_digits=6, decimal_places=2)
    is_active = models.BooleanField(default=True)
    vendor = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True,
                               limit_choices_to={'user_type': 'vendor'},
                               related_name='provided_meal_plans')

    def __str__(self):
        return f"{self.name} ({self.meal_type})"

class Subscription(models.Model):
    STATUS_CHOICES = (
        ("active", "Active"),
        ("paused", "Paused"),
        ("expired", "Expired"),
        ("cancelled", "Cancelled"),
    )
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'user_type': 'resident'})
    meal_plan = models.ForeignKey(MealPlan, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    total_price = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")
    subscribed_on = models.DateTimeField(auto_now_add=True)
    is_paid = models.BooleanField(default=False) 

    def __str__(self):
        return f"{self.user.username}'s {self.meal_plan.name} subscription"

class Order(models.Model):
    ORDER_STATUS_CHOICES = (
        ("pending", "Pending"),
        ("prepared", "Prepared"),
        ("out_for_delivery", "Out for Delivery"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    )
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'user_type': 'resident'})
    meal_plan = models.ForeignKey(MealPlan, on_delete=models.CASCADE)
    order_date = models.DateField()
    status = models.CharField(max_length=20, choices=ORDER_STATUS_CHOICES, default="pending")
    delivery_agent = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True,
                                       limit_choices_to={'user_type': 'delivery_agent'},
                                       related_name='assigned_orders')
    assigned_time = models.DateTimeField(null=True, blank=True)
    delivered_time = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Order for {self.user.username} on {self.order_date} ({self.meal_plan.name})"

class Payment(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    subscription = models.ForeignKey(Subscription, on_delete=models.SET_NULL, null=True, blank=True)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    payment_date = models.DateTimeField(auto_now_add=True)
    is_successful = models.BooleanField(default=False)

    def __str__(self):
        return f"Payment of {self.amount} by {self.user.username}"