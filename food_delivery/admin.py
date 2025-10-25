from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, SubscriptionPlan, VendorSubscription, VendorMenuItem, DailyMenu, UserSubscription, DailyOrder, DailyOrderItem, Payment

# Custom User Admin
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'user_type', 'phone_number', 'is_staff')
    list_filter = ('user_type', 'is_staff', 'is_superuser')
    fieldsets = UserAdmin.fieldsets + (
        ('Additional Info', {
            'fields': ('user_type', 'phone_number', 'address')
        }),
    )

# Subscription Plan Admin
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'level', 'membership_fee', 'duration_days', 'is_active')
    list_filter = ('level', 'is_active')
    search_fields = ('name', 'description')
    list_editable = ('is_active',)

# Vendor Subscription Admin
class VendorSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('vendor', 'subscription_plan', 'is_active', 'joined_at')
    list_filter = ('is_active', 'subscription_plan')
    search_fields = ('vendor__username', 'subscription_plan__name')

# Vendor Menu Item Admin
class VendorMenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'vendor', 'subscription_plan', 'meal_type', 'price', 'is_available')
    list_filter = ('subscription_plan', 'meal_type', 'is_available', 'vendor')
    search_fields = ('name', 'description')
    list_editable = ('price', 'is_available')

# Daily Menu Admin
class DailyMenuAdmin(admin.ModelAdmin):
    list_display = ('vendor', 'subscription_plan', 'menu_date', 'meal_type', 'is_active')
    list_filter = ('subscription_plan', 'meal_type', 'menu_date', 'is_active')
    search_fields = ('vendor__username', 'subscription_plan__name')
    filter_horizontal = ('available_items',)

# User Subscription Admin
class UserSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'subscription_plan', 'start_date', 'end_date', 'status', 'is_paid')
    list_filter = ('status', 'is_paid', 'subscription_plan')
    search_fields = ('user__username', 'subscription_plan__name')

# Daily Order Admin
class DailyOrderAdmin(admin.ModelAdmin):
    list_display = ('user', 'subscription_plan', 'order_date', 'meal_type', 'status', 'delivery_agent')
    list_filter = ('status', 'meal_type', 'order_date', 'subscription_plan')
    search_fields = ('user__username', 'delivery_agent__username')
    readonly_fields = ('ordered_at',)

# Daily Order Item Admin
class DailyOrderItemAdmin(admin.ModelAdmin):
    list_display = ('daily_order', 'menu_item', 'quantity', 'price_at_order_time')
    list_filter = ('menu_item__meal_type',)
    search_fields = ('daily_order__user__username', 'menu_item__name')

# Payment Admin
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'payment_date', 'is_successful')
    list_filter = ('is_successful', 'payment_date')
    search_fields = ('user__username',)
    readonly_fields = ('payment_date',)

# Register all models
admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(SubscriptionPlan, SubscriptionPlanAdmin)
admin.site.register(VendorSubscription, VendorSubscriptionAdmin)
admin.site.register(VendorMenuItem, VendorMenuItemAdmin)
admin.site.register(DailyMenu, DailyMenuAdmin)
admin.site.register(UserSubscription, UserSubscriptionAdmin)
admin.site.register(DailyOrder, DailyOrderAdmin)
admin.site.register(DailyOrderItem, DailyOrderItemAdmin)
admin.site.register(Payment, PaymentAdmin)