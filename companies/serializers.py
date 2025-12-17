from rest_framework import serializers
from .models import Company


class CompanySerializer(serializers.ModelSerializer):
    """Serializer para el modelo Company"""
    subscription_active = serializers.BooleanField(read_only=True)
    subscription_plan = serializers.CharField(source='subscriptions.first.plan_name', read_only=True)
    user_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Company
        fields = [
            'id', 'name', 'rut', 'address', 'phone', 'email', 
            'plan', 'is_active', 'created_at', 'subscription_active',
            'subscription_plan', 'user_count'
        ]
        read_only_fields = ['id', 'created_at']
    
    def get_user_count(self, obj):
        from accounts.models import User
        return User.objects.filter(company=obj).count()


class CompanyListSerializer(serializers.ModelSerializer):
    """Serializer para listar empresas"""
    user_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Company
        fields = [
            'id', 'name', 'rut', 'plan', 'is_active', 
            'created_at', 'user_count'
        ]
    
    def get_user_count(self, obj):
        from accounts.models import User
        return User.objects.filter(company=obj).count()


class CompanyCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear empresa"""
    
    class Meta:
        model = Company
        fields = ['name', 'rut', 'address', 'phone', 'email', 'plan']
    
    def validate_rut(self, value):
        from accounts.validators import validate_rut_chile
        try:
            validate_rut_chile(value)
        except Exception as e:
            raise serializers.ValidationError(str(e))
        return value



class CompanyUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualizar empresa"""
    
    class Meta:
        model = Company
        fields = ['name', 'address', 'phone', 'email', 'is_active']
    
    def validate_rut(self, value):
        # RUT no se puede modificar una vez creado
        if self.instance and value != self.instance.rut:
            raise serializers.ValidationError('No se puede modificar el RUT de una empresa existente')
        return value


class CompanyStatsSerializer(serializers.Serializer):
    """Serializer para estadísticas de empresa"""
    total_users = serializers.IntegerField()
    total_products = serializers.IntegerField()
    total_sales_today = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_sales_month = serializers.DecimalField(max_digits=12, decimal_places=2)
    active_branches = serializers.IntegerField()
    low_stock_products = serializers.IntegerField()
    pending_orders = serializers.IntegerField()
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        
        # Formatear números
        if data.get('total_sales_today'):
            data['total_sales_today'] = float(data['total_sales_today'])
        if data.get('total_sales_month'):
            data['total_sales_month'] = float(data['total_sales_month'])
        
        return data
