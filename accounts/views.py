


from rest_framework import status, viewsets, permissions
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import models

from .models import User
from .serializers import (
    UserSerializer, UserLoginSerializer, UserProfileSerializer,
    UserListSerializer, ChangePasswordSerializer, UserRoleUpdateSerializer
)


from .permissions import IsOwnerOrSuperAdmin, IsSuperAdmin, IsAdminCliente, CanManageCompany
from companies.models import Company


class UserViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de usuarios"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return UserListSerializer
        elif self.action == 'retrieve':
            return UserProfileSerializer
        elif self.action == 'change_password':
            return ChangePasswordSerializer
        elif self.action == 'update_role':
            return UserRoleUpdateSerializer
        return UserSerializer
    

    def get_permissions(self):
        if self.action == 'create':
            permission_classes = [permissions.IsAuthenticated, CanManageCompany]
        elif self.action in ['update', 'partial_update', 'destroy']:
            permission_classes = [permissions.IsAuthenticated, IsOwnerOrSuperAdmin]
        elif self.action == 'update_role':
            permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
        else:
            permission_classes = [permissions.IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Filtrar usuarios por empresa del usuario actual"""
        user = self.request.user
        
        if user.is_superuser or user.role == 'super_admin':
            return User.objects.all()
        elif user.company:
            return User.objects.filter(company=user.company)
        else:
            return User.objects.filter(id=user.id)
    
    def perform_create(self, serializer):
        """Crear usuario asociado a la empresa correcta."""
        user = self.request.user
        
        # Si el creador es super_admin, la empresa viene en los datos validados
        if user.role == 'super_admin':
            # La empresa se extrae de los datos validados del serializer
            # y se pasa directamente al método save.
            serializer.save()
        else:
            # Para otros roles, se asocia a la empresa del creador
            serializer.save(company=user.company)
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        """Obtener perfil del usuario actual"""
        serializer = UserProfileSerializer(request.user)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def change_password(self, request):
        """Cambiar contraseña del usuario actual"""
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={'request': request}
        )
        
        if serializer.is_valid():
            serializer.save()
            return Response({'message': 'Contraseña cambiada exitosamente'})
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['patch'])
    def update_role(self, request, pk=None):
        """Actualizar rol de usuario (solo super_admin)"""
        user = self.get_object()
        serializer = UserRoleUpdateSerializer(
            user,
            data=request.data,
            context={'request': request}
        )
        
        if serializer.is_valid():
            serializer.save()
            return Response({'message': 'Rol actualizado exitosamente'})
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def toggle_active(self, request, pk=None):
        """Activar/desactivar usuario"""
        user = self.get_object()
        
        # Verificar permisos
        if not (request.user.is_superuser or 
                request.user.role == 'super_admin' or
                (request.user.role == 'admin_cliente' and user.company == request.user.company)):
            return Response(
                {'error': 'No tienes permisos para realizar esta acción'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        user.is_active = not user.is_active
        user.save()
        
        status_text = 'activado' if user.is_active else 'desactivado'
        return Response({'message': f'Usuario {status_text} exitosamente'})


class CustomTokenObtainPairView(TokenObtainPairView):
    """Vista personalizada para obtener tokens JWT"""
    serializer_class = UserLoginSerializer
    
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': UserProfileSerializer(user).data
        })


class UserStatsView(viewsets.ViewSet):
    """Vista para estadísticas de usuarios"""
    permission_classes = [permissions.IsAuthenticated]
    
    def list(self, request):
        """Obtener estadísticas de usuarios"""
        user = request.user
        
        if user.is_superuser or user.role == 'super_admin':
            total_users = User.objects.count()
            active_users = User.objects.filter(is_active=True).count()
            users_by_role = User.objects.values('role').annotate(
                count=models.Count('id')
            )
        elif user.company:
            total_users = User.objects.filter(company=user.company).count()
            active_users = User.objects.filter(company=user.company, is_active=True).count()
            users_by_role = User.objects.filter(company=user.company).values('role').annotate(
                count=models.Count('id')
            )
        else:
            return Response({'error': 'Acceso denegado'}, status=403)
        

        return Response({
            'total_users': total_users,
            'active_users': active_users,
            'inactive_users': total_users - active_users,
            'users_by_role': users_by_role
        })



class CreateAdminClienteView(APIView):
    """Vista para crear admin cliente (solo super_admin)"""
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    
    def post(self, request):
        """Crear nuevo admin cliente"""
        from .serializers import UserSerializer
        from companies.models import Company
        
        # Datos del request
        username = request.data.get('username')
        email = request.data.get('email')
        password = request.data.get('password')
        first_name = request.data.get('first_name')
        last_name = request.data.get('last_name')
        rut = request.data.get('rut', '')
        company_id = request.data.get('company')
        
        # Validaciones
        if not all([username, email, password, first_name, last_name, company_id]):
            return Response(
                {'error': 'Todos los campos obligatorios deben ser completados'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Verificar que el usuario no existe
        if User.objects.filter(username=username).exists():
            return Response(
                {'error': 'El nombre de usuario ya existe'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if User.objects.filter(email=email).exists():
            return Response(
                {'error': 'El email ya existe'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Verificar que la empresa existe
        try:
            company = Company.objects.get(id=company_id)
        except Company.DoesNotExist:
            return Response(
                {'error': 'La empresa especificada no existe'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Crear el usuario admin cliente
        user_data = {
            'username': username,
            'email': email,
            'password': password,
            'first_name': first_name,
            'last_name': last_name,
            'rut': rut,
            'role': 'admin_cliente',
            'company': company.id,
            'is_active': True
        }
        
        serializer = UserSerializer(data=user_data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                'message': 'Admin cliente creado exitosamente',
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'role': user.role,
                    'company': {
                        'id': company.id,
                        'name': company.name
                    }
                }
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
