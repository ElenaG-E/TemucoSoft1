
from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db import models
from django.utils import timezone

from .models import Subscription, PlanFeature
from .serializers import (
    SubscriptionSerializer, SubscriptionCreateSerializer, SubscriptionUpdateSerializer,
    SubscriptionListSerializer, PlanFeaturesSerializer, SubscriptionStatsSerializer
)
from accounts.permissions import IsSuperAdmin


class SubscriptionViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de suscripciones"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return SubscriptionCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return SubscriptionUpdateSerializer
        elif self.action == 'list':
            return SubscriptionListSerializer
        return SubscriptionSerializer
    
    def get_permissions(self):
        if self.action == 'create':
            permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
        elif self.action in ['update', 'partial_update', 'destroy']:
            permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
        else:
            permission_classes = [permissions.IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Filtrar suscripciones según el rol del usuario"""
        user = self.request.user
        
        if user.is_superuser or user.role == 'super_admin':
            return Subscription.objects.all()
        elif user.company:
            return Subscription.objects.filter(company=user.company)
        else:
            return Subscription.objects.none()
    
    def perform_create(self, serializer):
        """Crear suscripción y desactivar otras activas"""
        subscription = serializer.save()
        
        # Desactivar otras suscripciones activas de la misma empresa
        Subscription.objects.filter(
            company=subscription.company,
            active=True
        ).exclude(id=subscription.id).update(active=False)
    
    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """Activar suscripción"""
        subscription = self.get_object()
        subscription.active = True
        subscription.save()
        
        # Desactivar otras suscripciones activas
        Subscription.objects.filter(
            company=subscription.company,
            active=True
        ).exclude(id=subscription.id).update(active=False)
        
        return Response({'message': 'Suscripción activada exitosamente'})
    
    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """Desactivar suscripción"""
        subscription = self.get_object()
        subscription.active = False
        subscription.save()
        
        return Response({'message': 'Suscripción desactivada exitosamente'})
    
    @action(detail=True, methods=['get'])
    def features(self, request, pk=None):
        """Obtener características de la suscripción"""
        subscription = self.get_object()
        
        # Obtener características del plan
        features = PlanFeature.objects.filter(plan=subscription.plan_name)
        
        features_data = []
        for feature in features:
            features_data.append({
                'feature_type': feature.get_feature_type_display(),
                'feature_value': feature.feature_value,
                'description': feature.description
            })
        
        return Response({
            'plan_name': subscription.get_plan_name_display(),
            'features': features_data
        })
    
    @action(detail=False, methods=['get'])
    def plans(self, request):
        """Obtener lista de planes disponibles"""
        plans = [
            {'plan': 'basico', 'name': 'Básico'},
            {'plan': 'intermedio', 'name': 'Intermedio'},
            {'plan': 'avanzado', 'name': 'Avanzado'},
            {'plan': 'empresarial', 'name': 'Empresarial'}
        ]
        
        return Response(plans)
    
    @action(detail=False, methods=['get'])
    def expiring_soon(self, request):
        """Obtener suscripciones que expiran pronto"""
        days = int(request.query_params.get('days', 30))
        
        queryset = self.get_queryset().filter(
            active=True,
            end_date__gte=timezone.now(),
            end_date__lte=timezone.now() + timezone.timedelta(days=days)
        )
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = SubscriptionListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = SubscriptionListSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Obtener estadísticas de suscripciones"""
        queryset = self.get_queryset()
        
        total_subscriptions = queryset.count()
        active_subscriptions = queryset.filter(active=True, end_date__gte=timezone.now()).count()
        expired_subscriptions = queryset.filter(end_date__lt=timezone.now()).count()
        
        # Suscripciones que expiran pronto (próximos 30 días)
        expiring_soon = queryset.filter(
            active=True,
            end_date__gte=timezone.now(),
            end_date__lte=timezone.now() + timezone.timedelta(days=30)
        ).count()
        
        # Distribución por plan
        plan_distribution = queryset.values('plan_name').annotate(
            count=models.Count('id')
        )
        
        # Ingresos totales (estimado)
        total_revenue = queryset.aggregate(
            total=models.Sum('total_amount')
        )['total'] or 0
        
        # Ingresos de este mes
        month_start = timezone.now().replace(day=1)
        revenue_this_month = queryset.filter(
            created_at__gte=month_start
        ).aggregate(
            total=models.Sum('total_amount')
        )['total'] or 0
        
        # Duración promedio de suscripciones
        duration_data = []
        for sub in queryset.filter(start_date__isnull=False, end_date__isnull=False):
            duration = (sub.end_date - sub.start_date).days
            duration_data.append(duration)
        
        if duration_data:
            average_duration = sum(duration_data) / len(duration_data)
        else:
            average_duration = 0
        
        return Response({
            'total_subscriptions': total_subscriptions,
            'active_subscriptions': active_subscriptions,
            'expired_subscriptions': expired_subscriptions,
            'expiring_soon_subscriptions': expiring_soon,
            'plan_distribution': list(plan_distribution),
            'total_revenue': float(total_revenue),
            'revenue_this_month': float(revenue_this_month),
            'average_subscription_duration': average_duration
        })


class PlanFeatureViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de características de planes"""
    queryset = PlanFeature.objects.all()
    serializer_class = PlanFeaturesSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    
    def get_queryset(self):
        """Filtrar características según el plan"""
        plan = self.request.query_params.get('plan')
        if plan:
            return PlanFeature.objects.filter(plan=plan)
        return PlanFeature.objects.all()
    
    @action(detail=False, methods=['get'])
    def by_plan(self, request):
        """Obtener características agrupadas por plan"""
        queryset = PlanFeature.objects.all()
        
        from collections import defaultdict
        plan_features = defaultdict(list)
        
        for feature in queryset:
            plan_features[feature.plan].append({
                'feature_type': feature.get_feature_type_display(),
                'feature_value': feature.feature_value,
                'description': feature.description
            })
        
        result = []
        for plan, features in plan_features.items():
            result.append({
                'plan': plan,
                'features': features
            })
        

        return Response(result)


class SubscribeView(APIView):
    """Vista para crear suscripción de empresa"""
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    
    def post(self, request, company_id):
        """Crear nueva suscripción para una empresa"""
        from companies.models import Company
        from .serializers import SubscriptionCreateSerializer
        
        try:
            company = Company.objects.get(id=company_id)
        except Company.DoesNotExist:
            return Response(
                {'error': 'Empresa no encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Datos de la suscripción
        data = request.data.copy()
        data['company'] = company_id
        
        serializer = SubscriptionCreateSerializer(data=data, context={'request': request})
        
        if serializer.is_valid():
            subscription = serializer.save()
            
            # Desactivar otras suscripciones activas
            Subscription.objects.filter(
                company=company,
                active=True
            ).exclude(id=subscription.id).update(active=False)
            
            return Response({
                'message': 'Suscripción creada exitosamente',
                'subscription_id': subscription.id,
                'plan_name': subscription.get_plan_name_display()
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
