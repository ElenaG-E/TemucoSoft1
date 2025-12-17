from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import OrderViewSet

app_name = 'orders'

router = DefaultRouter()
router.register(r'orders', OrderViewSet, basename='order')

urlpatterns = [
    # URLs del router
    path('', include(router.urls)),
]
