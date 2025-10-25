# food_delivery/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, MealType, SubscriptionPlan, UserSubscription, \
                    VendorMenuItem, DailyMenu, DailyOrder, DailyOrderItem, Payment

# Register your custom user model
@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        (None, {'fields': ('user_type', 'phone_number', 'address')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {'fields': ('user_type', 'phone_number', 'address')}),
    )
    list_display = ('username', 'email', 'user_type', 'is_staff', 'is_active')
    list_filter = ('user_type', 'is_staff', 'is_active')

# Register new models
admin.site.register(MealType)
admin.site.register(SubscriptionPlan)
admin.site.register(UserSubscription)
admin.site.register(VendorMenuItem)
admin.site.register(DailyMenu)
admin.site.register(DailyOrder)
admin.site.register(DailyOrderItem)
admin.site.register(Payment)

# You would unregister MealPlan and Subscription if they were still registered from before.
# Since we explicitly changed them, Django will usually handle this.