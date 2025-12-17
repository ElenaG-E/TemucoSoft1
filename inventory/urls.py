from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import BranchViewSet, InventoryViewSet

app_name = 'inventory'

router = DefaultRouter()
router.register(r'branches', BranchViewSet, basename='branch')
router.register(r'inventory', InventoryViewSet, basename='inventory')

urlpatterns = [
    # URLs del router
    path('', include(router.urls)),
]
