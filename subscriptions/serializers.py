from rest_framework import serializers
from django.db import models
from .models import Subscription, PlanFeature


class PlanFeatureSerializer(serializers.ModelSerializer):
    """Serializer para el modelo PlanFeature"""
    plan_display = serializers.CharField(source='get_plan_display', read_only=True)
    feature_type_display = serializers.CharField(source='get_feature_type_display', read_only=True)
    
    class Meta:
        model = PlanFeature
        fields = [
            'id', 'plan', 'plan_display', 'feature_type', 'feature_type_display',
            'feature_value', 'description'
        ]
        read_only_fields = ['id']


class SubscriptionSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Subscription"""
    company_name = serializers.CharField(source='company.name', read_only=True)
    plan_name_display = serializers.CharField(source='get_plan_name_display', read_only=True)
    days_remaining = serializers.IntegerField(read_only=True)
    is_expired = serializers.BooleanField(read_only=True)
    is_expiring_soon = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Subscription
        fields = [
            'id', 'company', 'company_name', 'plan_name', 'plan_name_display',
            'start_date', 'end_date', 'active', 'created_at', 'days_remaining',
            'is_expired', 'is_expiring_soon'
        ]
        read_only_fields = ['id', 'created_at', 'days_remaining', 'is_expired', 'is_expiring_soon']


class SubscriptionCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear suscripciones"""
    
    class Meta:
        model = Subscription
        fields = ['company', 'plan_name', 'start_date', 'end_date']
    
    def validate(self, attrs):
        start_date = attrs.get('start_date')
        end_date = attrs.get('end_date')
        
        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError("La fecha de fin debe ser posterior a la fecha de inicio")
        
        # Verificar que la empresa no tenga otra suscripción activa
        company = attrs.get('company')
        if company and Subscription.objects.filter(company=company, active=True).exists():
            raise serializers.ValidationError("La empresa ya tiene una suscripción activa")
        
        return attrs


class SubscriptionUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualizar suscripciones"""
    
    class Meta:
        model = Subscription
        fields = ['active', 'end_date']
    
    def validate_end_date(self, value):
        if value and value <= self.instance.start_date:
            raise serializers.ValidationError("La fecha de fin debe ser posterior a la fecha de inicio")
        return value


class SubscriptionListSerializer(serializers.ModelSerializer):
    """Serializer para listar suscripciones"""
    company_name = serializers.CharField(source='company.name', read_only=True)
    plan_name_display = serializers.CharField(source='get_plan_name_display', read_only=True)
    status = serializers.CharField(read_only=True)
    days_remaining = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Subscription
        fields = [
            'id', 'company_name', 'plan_name', 'plan_name_display',
            'start_date', 'end_date', 'status', 'days_remaining'
        ]
    
    def get_status(self, obj):
        if obj.is_expired:
            return 'expirada'
        elif obj.is_expiring_soon:
            return 'pronto_a_expirar'
        elif obj.active:
            return 'activa'
        else:
            return 'inactiva'


class PlanFeaturesSerializer(serializers.Serializer):
    """Serializer para características de planes"""
    plan = serializers.CharField()
    features = serializers.ListField(
        child=serializers.DictField()
    )


class SubscriptionStatsSerializer(serializers.Serializer):
    """Serializer para estadísticas de suscripciones"""
    total_subscriptions = serializers.IntegerField()
    active_subscriptions = serializers.IntegerField()
    expired_subscriptions = serializers.IntegerField()
    expiring_soon_subscriptions = serializers.IntegerField()
    plan_distribution = serializers.ListField(
        child=serializers.DictField()
    )
    total_revenue = serializers.DecimalField(max_digits=15, decimal_places=2)
    revenue_this_month = serializers.DecimalField(max_digits=15, decimal_places=2)
    average_subscription_duration = serializers.FloatField()
