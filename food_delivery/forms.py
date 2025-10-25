# food_delivery/forms.py
from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import CustomUser
from datetime import date, timedelta

class CustomUserCreationForm(UserCreationForm):
    # Add custom fields to the registration form
    user_type = forms.ChoiceField(choices=CustomUser.USER_TYPE_CHOICES, initial='resident')
    phone_number = forms.CharField(max_length=15, required=False)
    address = forms.CharField(widget=forms.Textarea, required=False)

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = UserCreationForm.Meta.fields + ('user_type', 'phone_number', 'address',)

class CustomUserChangeForm(UserChangeForm):
    class Meta:
        model = CustomUser
        fields = UserChangeForm.Meta.fields

class SubscribeForm(forms.Form):
    duration_choices = [
        (7, "1 Week"),
        (14, "2 Weeks"),
        (30, "1 Month"),
        (90, "3 Months"),
        (180, "6 Months"),
    ]
    duration_days = forms.IntegerField(
        label="Subscription Duration",
        widget=forms.Select(choices=duration_choices),
        initial=30
    )