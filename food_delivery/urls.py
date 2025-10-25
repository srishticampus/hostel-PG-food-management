from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),

    # Resident URLs
    path('subscriptions/plans/', views.subscription_plans_view, name='subscription_plans'),
    path('subscribe/<int:plan_id>/', views.subscribe_to_plan_view, name='subscribe_to_plan'),
    path('order/daily/', views.resident_daily_order_select, name='resident_daily_order_select'),

    # Vendor URLs
    path('vendor/subscription-plans/', views.vendor_subscription_plans, name='vendor_subscription_plans'),
    path('vendor/menu-items/', views.vendor_menu_item_list, name='vendor_menu_item_list'),
    path('vendor/menu-items/add/', views.vendor_menu_item_create, name='vendor_menu_item_create'),
    path('vendor/menu-items/<int:pk>/edit/', views.vendor_menu_item_update, name='vendor_menu_item_update'),
    path('vendor/daily-menu/', views.vendor_daily_menu_create_update, name='vendor_daily_menu_create_update'),

    # Admin URLs
    path('admin-subscription-plans/', views.admin_subscription_plans_list, name='admin_subscription_plans_list'),
    path('admin-subscription-plans/add/', views.admin_subscription_plan_create, name='admin_subscription_plan_create'),
    path('admin-subscription-plans/<int:pk>/edit/', views.admin_subscription_plan_update, name='admin_subscription_plan_update'),
    path('admin-daily-orders/pending/', views.admin_pending_daily_orders_view, name='admin_pending_daily_orders'),
    path('admin-daily-order/<int:order_id>/assign-agent/', views.admin_assign_delivery_agent_to_daily_order, name='admin_assign_delivery_agent_to_daily_order'),

    # Delivery Agent URLs
    path('delivery-agent/daily-order/<int:order_id>/update-status/', views.delivery_agent_update_daily_order_status, name='delivery_agent_update_daily_order_status'),
]