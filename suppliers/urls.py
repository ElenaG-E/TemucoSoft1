from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import SupplierViewSet, PurchaseViewSet

app_name = 'suppliers'

router = DefaultRouter()
router.register(r'suppliers', SupplierViewSet, basename='supplier')
router.register(r'purchases', PurchaseViewSet, basename='purchase')

urlpatterns = [
    # URLs del router
    path('', include(router.urls)),
]
