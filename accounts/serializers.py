from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from .models import User


class UserSerializer(serializers.ModelSerializer):
    """Serializer para el modelo User"""
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name', 
            'role', 'rut', 'company', 'is_active', 'password', 'password_confirm'
        ]
        read_only_fields = ['id', 'is_active']
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Las contraseñas no coinciden")
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        user = User.objects.create_user(**validated_data)
        return user
    
    def update(self, instance, validated_data):
        validated_data.pop('password_confirm', None)
        password = validated_data.pop('password', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        if password:
            instance.set_password(password)
        
        instance.save()
        return instance


class UserLoginSerializer(serializers.Serializer):
    """Serializer para login de usuario"""
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)
    
    def validate(self, attrs):
        username = attrs.get('username')
        password = attrs.get('password')
        
        if username and password:
            user = authenticate(username=username, password=password)
            
            if not user:
                raise serializers.ValidationError('Credenciales inválidas')
            
            if not user.is_active:
                raise serializers.ValidationError('Usuario desactivado')
            
            attrs['user'] = user
            return attrs
        else:
            raise serializers.ValidationError('Se requiere username y password')


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer para el perfil de usuario"""
    company_name = serializers.CharField(source='company.name', read_only=True)
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name', 
            'role', 'rut', 'company', 'company_name', 'created_at'
        ]
        read_only_fields = ['id', 'role', 'company', 'created_at']


class UserListSerializer(serializers.ModelSerializer):
    """Serializer para listar usuarios"""
    company_name = serializers.CharField(source='company.name', read_only=True)
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'full_name', 'role', 
            'company_name', 'is_active', 'created_at'
        ]
    
    def get_full_name(self, obj):
        if obj.first_name or obj.last_name:
            return f"{obj.first_name} {obj.last_name}".strip()
        return obj.username


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer para cambiar contraseña"""
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, validators=[validate_password])
    new_password_confirm = serializers.CharField(required=True)
    
    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Contraseña actual incorrecta')
        return value
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError("Las contraseñas nuevas no coinciden")
        return attrs
    
    def save(self):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user


class UserRoleUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualizar roles de usuario"""
    
    class Meta:
        model = User
        fields = ['role', 'company']
    
    def validate_role(self, value):
        # Solo super_admin puede cambiar roles
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            if not request.user.is_superuser and request.user.role != 'super_admin':
                raise serializers.ValidationError('No tienes permisos para cambiar roles')
        return value
    
    def validate_company(self, value):
        # Solo super_admin puede cambiar empresa
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            if not request.user.is_superuser and request.user.role != 'super_admin':
                raise serializers.ValidationError('No tienes permisos para cambiar empresa')
        return value
