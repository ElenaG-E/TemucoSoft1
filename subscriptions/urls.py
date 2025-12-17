from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import SubscriptionViewSet, SubscribeView

app_name = 'subscriptions'

router = DefaultRouter()
router.register(r'subscriptions', SubscriptionViewSet, basename='subscription')

urlpatterns = [
    # Acción personalizada de suscripción
    path('<int:company_id>/subscribe/', SubscribeView.as_view(), name='subscribe'),
    
    # URLs del router
    path('', include(router.urls)),
]
