
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import UserViewSet, CustomTokenObtainPairView, UserStatsView, CreateAdminClienteView

app_name = 'accounts'

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')
router.register(r'stats', UserStatsView, basename='user-stats')

urlpatterns = [
    # Autenticación JWT
    path('login/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # Crear admin cliente (solo super_admin)
    path('create-admin/', CreateAdminClienteView.as_view(), name='create_admin_cliente'),
    
    # URLs del router
    path('', include(router.urls)),
]
