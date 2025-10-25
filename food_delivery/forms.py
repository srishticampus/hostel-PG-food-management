from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import CustomUser, SubscriptionPlan, UserSubscription, VendorMenuItem, DailyMenu, DailyOrder

class CustomUserCreationForm(UserCreationForm):
    user_type = forms.ChoiceField(choices=CustomUser.USER_TYPE_CHOICES, initial='resident')
    phone_number = forms.CharField(max_length=15, required=False)
    address = forms.CharField(widget=forms.Textarea, required=False)

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = UserCreationForm.Meta.fields + ('user_type', 'phone_number', 'address',)

class SubscriptionPlanForm(forms.ModelForm):
    class Meta:
        model = SubscriptionPlan
        fields = ['name', 'level', 'description', 'membership_fee', 'duration_days', 'is_active']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

class VendorMenuItemForm(forms.ModelForm):
    class Meta:
        model = VendorMenuItem
        fields = ['subscription_plan', 'name', 'description', 'price', 'meal_type', 'image', 'is_available']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        vendor = kwargs.pop('vendor', None)
        super().__init__(*args, **kwargs)
        if vendor:
            # Only show plans that this vendor is subscribed to
            from .models import VendorSubscription
            self.fields['subscription_plan'].queryset = SubscriptionPlan.objects.filter(
                vendorsubscription__vendor=vendor,
                vendorsubscription__is_active=True
            )

class DailyMenuForm(forms.ModelForm):
    class Meta:
        model = DailyMenu
        fields = ['subscription_plan', 'menu_date', 'meal_type', 'available_items', 'is_active']
        widgets = {
            'menu_date': forms.DateInput(attrs={'type': 'date'}),
            'available_items': forms.CheckboxSelectMultiple,
        }

    def __init__(self, *args, **kwargs):
        vendor = kwargs.pop('vendor', None)
        super().__init__(*args, **kwargs)
        if vendor:
            from .models import VendorSubscription
            # Only show plans that this vendor is subscribed to
            self.fields['subscription_plan'].queryset = SubscriptionPlan.objects.filter(
                vendorsubscription__vendor=vendor,
                vendorsubscription__is_active=True
            )
            # Only show items that belong to this vendor
            self.fields['available_items'].queryset = VendorMenuItem.objects.filter(
                vendor=vendor,
                is_available=True
            )

class DailyOrderSelectionForm(forms.Form):
    def __init__(self, *args, **kwargs):
        daily_menu = kwargs.pop('daily_menu')
        super().__init__(*args, **kwargs)

        self.menu_items = daily_menu.available_items.all()
        for item in self.menu_items:
            self.fields[f'quantity_{item.id}'] = forms.IntegerField(
                min_value=0,
                max_value=10,
                initial=0,
                required=False,
                label=f'{item.name} (₹{item.price})',
                widget=forms.NumberInput(attrs={'class': 'quantity-input'})
            )
            self.fields[f'price_{item.id}'] = forms.DecimalField(
                initial=item.price,
                widget=forms.HiddenInput(),
                required=True
            )

    def clean(self):
        cleaned_data = super().clean()
        has_selection = False
        for field_name, value in cleaned_data.items():
            if field_name.startswith('quantity_') and value and value > 0:
                has_selection = True
                break
        
        if not has_selection:
            raise forms.ValidationError("Please select at least one item to order.")
        
        return cleaned_data

# Keep other forms the same...
class VendorUpdateDailyOrderStatusForm(forms.ModelForm):
    class Meta:
        model = DailyOrder
        fields = ['status']
        widgets = {
            'status': forms.Select(choices=[
                ('prepared', 'Prepared'),
                ('cancelled', 'Cancelled by Vendor')
            ])
        }

class DeliveryAgentUpdateDailyOrderStatusForm(forms.ModelForm):
    class Meta:
        model = DailyOrder
        fields = ['status']
        widgets = {
            'status': forms.Select(choices=[
                ('out_for_delivery', 'Out for Delivery'),
                ('delivered', 'Delivered'),
                ('cancelled', 'Cancelled by Delivery Agent')
            ])
        }

class AdminAssignDeliveryAgentForm(forms.ModelForm):
    class Meta:
        model = DailyOrder
        fields = ['delivery_agent']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['delivery_agent'].queryset = CustomUser.objects.filter(user_type='delivery_agent')
        self.fields['delivery_agent'].empty_label = "Select Delivery Agent"