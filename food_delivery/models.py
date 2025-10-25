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

class MealType(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name

class SubscriptionPlan(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    base_price = models.DecimalField(max_digits=8, decimal_places=2)
    duration_days = models.IntegerField(
        help_text="Duration of the plan in days (e.g., 30 for a monthly plan)"
    )
    meal_types_included = models.ManyToManyField(MealType, help_text="Meal types covered by this plan")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name

class UserSubscription(models.Model):
    STATUS_CHOICES = (
        ("active", "Active"),
        ("paused", "Paused"),
        ("expired", "Expired"),
        ("cancelled", "Cancelled"),
    )
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'user_type': 'resident'}, related_name='user_subscriptions')
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    total_amount_paid = models.DecimalField(max_digits=8, decimal_places=2) 
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")
    is_paid = models.BooleanField(default=False) 
    subscribed_on = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username}'s {self.plan.name} subscription ({self.status})"

class Order(models.Model):
    ORDER_STATUS_CHOICES = (
        ("pending", "Pending"),
        ("prepared", "Prepared"),
        ("out_for_delivery", "Out for Delivery"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    )
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'user_type': 'resident'})
    meal_plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE)
    order_date = models.DateField()
    status = models.CharField(max_length=20, choices=ORDER_STATUS_CHOICES, default="pending")
    delivery_agent = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True,
                                       limit_choices_to={'user_type': 'delivery_agent'},
                                       related_name='assigned_orders')
    assigned_time = models.DateTimeField(null=True, blank=True)
    delivered_time = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Order for {self.user.username} on {self.order_date} ({self.meal_plan.name})"
    
class VendorMenuItem(models.Model):
    # MealType choices for individual items
    ITEM_MEAL_TYPE_CHOICES = (
        ("breakfast", "Breakfast"),
        ("lunch", "Lunch"),
        ("snacks", "Snacks"),
        ("dinner", "Dinner"),
    )
    vendor = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'user_type': 'vendor'}, related_name='menu_items')
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=6, decimal_places=2) # Base price per item
    meal_type = models.CharField(max_length=20, choices=ITEM_MEAL_TYPE_CHOICES) # What type of meal this item belongs to
    image = models.ImageField(upload_to='menu_items/', blank=True, null=True) # Optional: if you want images
    is_available_globally = models.BooleanField(default=True, help_text="Is this item generally available from the vendor?")

    def __str__(self):
        return f"{self.name} by {self.vendor.username} ({self.meal_type})"

# --- 6. DailyMenu: NEW Model. What a vendor offers on a specific day for a specific meal type ---
class DailyMenu(models.Model):
    # This acts as the vendor's 'today's special' for a given meal slot
    vendor = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'user_type': 'vendor'}, related_name='daily_menus')
    menu_date = models.DateField(default=date.today)
    meal_type = models.ForeignKey(MealType, on_delete=models.CASCADE) # Links to our MealType model
    available_items = models.ManyToManyField(VendorMenuItem, help_text="Items available on this menu")
    # You might want to add a 'deadline_for_ordering' field here later

    class Meta:
        unique_together = ('vendor', 'menu_date', 'meal_type') # A vendor can only have one menu for a meal type per day
        ordering = ['menu_date', 'meal_type']

    def __str__(self):
        return f"{self.vendor.username}'s {self.meal_type.name} Menu for {self.menu_date}"

# --- 7. DailyOrder: Renamed from 'Order'. Represents a resident's daily selection based on subscription ---
class DailyOrder(models.Model):
    ORDER_STATUS_CHOICES = (
        ("pending", "Pending"), # Resident has selected but not confirmed/submitted (if multi-step)
        ("submitted", "Submitted"), # Resident confirmed
        ("prepared", "Prepared"),
        ("out_for_delivery", "Out for Delivery"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    )
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'user_type': 'resident'}, related_name='daily_orders')
    user_subscription = models.ForeignKey(UserSubscription, on_delete=models.CASCADE, related_name='daily_orders_from_subscription')
    order_date = models.DateField(default=date.today)
    meal_type = models.ForeignKey(MealType, on_delete=models.CASCADE) # The specific meal (Breakfast/Lunch/Dinner) this order is for
    status = models.CharField(max_length=20, choices=ORDER_STATUS_CHOICES, default="submitted") # Default to submitted if user makes selection
    delivery_agent = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True,
                                       limit_choices_to={'user_type': 'delivery_agent'},
                                       related_name='assigned_daily_orders')
    assigned_time = models.DateTimeField(null=True, blank=True)
    delivered_time = models.DateTimeField(null=True, blank=True)
    ordered_at = models.DateTimeField(auto_now_add=True) # When the resident confirmed their selection

    class Meta:
        unique_together = ('user', 'order_date', 'meal_type') # A resident can only order one meal of a specific type per day
        ordering = ['-order_date', 'meal_type']

    def __str__(self):
        return f"{self.user.username}'s {self.meal_type.name} Order for {self.order_date}"

    # Property to calculate total cost if items have prices and are not fully covered by subscription
    # For a student project, if subscriptions cover all, this might always be 0
    @property
    def total_order_cost(self):
        return sum(item.quantity * item.price_at_order_time for item in self.items.all())


# --- 8. DailyOrderItem: NEW Model. Details the items chosen in a DailyOrder ---
class DailyOrderItem(models.Model):
    daily_order = models.ForeignKey(DailyOrder, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(VendorMenuItem, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price_at_order_time = models.DecimalField(max_digits=6, decimal_places=2) # Price of item when order was placed

    class Meta:
        unique_together = ('daily_order', 'menu_item') # Prevent duplicate items in one order

    def __str__(self):
        return f"{self.quantity} x {self.menu_item.name} for Order {self.daily_order.id}"

# --- 9. Payment: Linked to UserSubscription (not DailyOrder initially) ---
# Assuming payment is for the overall subscription plan. If you later add a-la-carte "extra" payments,
# you'd need to modify this or create a separate payment model for daily orders.
class Payment(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='payments')
    user_subscription = models.ForeignKey(UserSubscription, on_delete=models.SET_NULL, null=True, blank=True, related_name='payments_for_subscription')
    # If a daily order needed extra payment, you'd add:
    # daily_order = models.ForeignKey(DailyOrder, on_delete=models.SET_NULL, null=True, blank=True, related_name='payment_for_order')
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    payment_date = models.DateTimeField(auto_now_add=True)
    is_successful = models.BooleanField(default=False)

    def __str__(self):
        return f"Payment of {self.amount} by {self.user.username}"