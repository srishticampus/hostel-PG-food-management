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

    # Vendor URLs
    path('vendor/order/<int:order_id>/update-status/', views.vendor_update_order_status, name='vendor_update_order_status'),

    # Delivery Agent URLs
    path('delivery-agent/order/<int:order_id>/update-status/', views.delivery_agent_update_order_status, name='delivery_agent_update_order_status'),

    # Admin URLs
    path('admin-orders/pending/', views.admin_pending_orders_view, name='admin_pending_orders'),
    path('admin-order/<int:order_id>/assign-agent/', views.admin_assign_delivery_agent, name='admin_assign_delivery_agent'),

]