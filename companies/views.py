from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from django.db import models

from .models import Company
from .serializers import (
    CompanySerializer, CompanyListSerializer, CompanyCreateSerializer,
    CompanyUpdateSerializer, CompanyStatsSerializer
)
from accounts.permissions import IsSuperAdmin


class CompanyViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de empresas"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return CompanyListSerializer
        elif self.action == 'create':
            return CompanyCreateSerializer
        elif self.action == 'partial_update':
            return CompanyUpdateSerializer
        elif self.action == 'stats':
            return CompanyStatsSerializer
        return CompanySerializer
    
    def get_permissions(self):
        if self.action == 'create':
            permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
        elif self.action in ['update', 'partial_update', 'destroy']:
            permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
        else:
            permission_classes = [permissions.IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Filtrar empresas según el rol del usuario"""
        user = self.request.user
        
        if user.is_superuser or user.role == 'super_admin':
            return Company.objects.all()
        elif user.company:
            return Company.objects.filter(id=user.company.id)
        else:
            return Company.objects.none()
    
    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        """Obtener estadísticas de la empresa"""
        company = self.get_object()
        
        # Contar usuarios
        total_users = company.users.count()
        
        # Contar productos
        from products.models import Product
        total_products = Product.objects.filter(company=company).count()
        
        # Contar ventas del día
        from sales.models import Sale
        today = timezone.now().date()
        total_sales_today = Sale.objects.filter(
            created_at__date=today,
            branch__company=company
        ).aggregate(
            total=models.Sum('total')
        )['total'] or 0
        
        # Contar ventas del mes
        month_start = timezone.now().replace(day=1)
        total_sales_month = Sale.objects.filter(
            created_at__gte=month_start,
            branch__company=company
        ).aggregate(
            total=models.Sum('total')
        )['total'] or 0
        
        # Contar sucursales activas
        from inventory.models import Branch
        active_branches = Branch.objects.filter(company=company, is_active=True).count()
        
        # Productos con stock bajo
        from inventory.models import Inventory
        low_stock_products = Inventory.objects.filter(
            branch__company=company,
            stock__lte=models.F('reorder_point')
        ).values('product').distinct().count()
        
        # Pedidos pendientes
        from orders.models import Order
        pending_orders = Order.objects.filter(
            status='pendiente',
            created_at__gte=month_start
        ).count()
        

        stats_data = {
            'total_users': total_users,
            'total_products': total_products,
            'total_sales_today': float(total_sales_today),
            'total_sales_month': float(total_sales_month),
            'active_branches': active_branches,
            'low_stock_products': low_stock_products,
            'pending_orders': pending_orders
        }
        
        serializer = CompanyStatsSerializer(stats_data)
        return Response(serializer.data)
