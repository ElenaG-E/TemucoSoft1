
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import CartViewSet, PaymentViewSet

from .template_views import (
    home_view, products_view, cart_view, orders_view,
    register_view, login_view, logout_view, contact_view, api_products, api_cart,
    api_auth_login, api_auth_logout, api_auth_register, super_admin_dashboard, super_admin_dashboard_fixed, test_modals_view, simple_dashboard_view, test_simple_view
)

app_name = 'shop'

router = DefaultRouter()
router.register(r'cart', CartViewSet, basename='cart')
router.register(r'payments', PaymentViewSet, basename='payment')

urlpatterns = [
    # Template views (HTML pages)
    path('', home_view, name='home'),
    path('products/', products_view, name='products'),
    path('cart/', cart_view, name='cart'),
    path('orders/', orders_view, name='orders'),
    path('register/', register_view, name='register'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('contact/', contact_view, name='contact'),


    path('super-admin/', super_admin_dashboard_fixed, name='super_admin_dashboard'),
    path('super-admin-fixed/', super_admin_dashboard_fixed, name='super_admin_dashboard_fixed'),
    path('test-modals/', test_modals_view, name='test_modals'),
    path('test-simple/', test_simple_view, name='test_simple'),
    path('simple-dashboard/', simple_dashboard_view, name='simple_dashboard'),

    # API endpoints for frontend
    path('api/products/', api_products, name='api_products'),
    path('api/cart/', api_cart, name='api_cart'),
    path('api/auth/login/', api_auth_login, name='api_auth_login'),
    path('api/auth/logout/', api_auth_logout, name='api_auth_logout'),
    path('api/auth/register/', api_auth_register, name='api_auth_register'),
    
    # URLs del router (JSON API)
    path('api/', include(router.urls)),
    
    # Include company and account APIs
    path('api/', include('companies.urls')),
    path('api/', include('accounts.urls')),
]
