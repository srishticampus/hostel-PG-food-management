# food_delivery/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('meal-plans/', views.meal_plans_view, name='meal_plans'),
    path('dashboard/', views.dashboard_view, name='dashboard'),

    # Authentication URLs
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('subscribe/<int:meal_plan_id>/', views.subscribe_view, name='subscribe'),
]