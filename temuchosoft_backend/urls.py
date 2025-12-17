
"""
URL configuration for temuchosoft_backend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""



from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)


urlpatterns = [

    # Redireccionar la página raíz al e-commerce
    path('', RedirectView.as_view(url='/shop/', permanent=False)),
    
    path('admin/', admin.site.urls),
    
    # Autenticación JWT
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # APIs principales
    path('api/accounts/', include('accounts.urls', namespace='accounts')),
    path('api/companies/', include('companies.urls', namespace='companies')),
    path('api/products/', include('products.urls', namespace='products')),
    path('api/suppliers/', include('suppliers.urls', namespace='suppliers')),
    path('api/inventory/', include('inventory.urls', namespace='inventory')),
    path('api/sales/', include('sales.urls', namespace='sales')),
    path('api/orders/', include('orders.urls', namespace='orders')),
    path('api/subscriptions/', include('subscriptions.urls', namespace='subscriptions')),
    path('api/shop/', include('shop.urls', namespace='shop')),
    path('api/reports/', include('reports.urls', namespace='reports')),
    

    # Templates para e-commerce
    path('shop/', include('shop.urls', namespace='shop_templates')),
]

# Servir archivos estáticos en desarrollo
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
