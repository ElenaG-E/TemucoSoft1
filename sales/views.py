from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import models
from django.utils import timezone
from django.db.models import Q

from .models import Sale, SaleItem
from .serializers import (
    SaleSerializer, SaleCreateSerializer, SaleUpdateSerializer,
    SaleListSerializer, DailySalesSerializer, SalesStatsSerializer,
    ProductSalesSerializer
)

from accounts.permissions import CanMakeSales, IsOwnerOrSuperAdmin


class SaleViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de ventas"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return SaleCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return SaleUpdateSerializer
        elif self.action == 'list':
            return SaleListSerializer
        return SaleSerializer
    

    def get_permissions(self):
        if self.action == 'create':
            permission_classes = [permissions.IsAuthenticated, CanMakeSales]
        elif self.action in ['update', 'partial_update']:
            permission_classes = [permissions.IsAuthenticated, CanMakeSales]
        else:
            permission_classes = [permissions.IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Filtrar ventas por empresa del usuario actual"""
        user = self.request.user
        
        if user.is_superuser or user.role == 'super_admin':
            return Sale.objects.all()
        elif user.company:
            return Sale.objects.filter(branch__company=user.company)
        else:
            return Sale.objects.none()
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['user'] = self.request.user
        return context
    
    def perform_create(self, serializer):
        """Crear venta asociada al usuario actual"""
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def daily(self, request):
        """Obtener ventas diarias"""
        queryset = self.get_queryset()
        
        # Filtros de fecha
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        branch_id = request.query_params.get('branch_id')
        
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)
        if branch_id:
            queryset = queryset.filter(branch_id=branch_id)
        
        # Agrupar por fecha
        from django.db.models import DateField
        from django.db.models.functions import Cast
        
        daily_sales = queryset.annotate(
            sale_date=Cast('created_at', DateField())
        ).values('sale_date').annotate(
            total_sales=models.Count('id'),
            total_revenue=models.Sum('total'),
            total_profit=models.Sum('total_items__total_profit'),
        ).order_by('-sale_date')
        
        # Calcular promedio de ticket
        for day in daily_sales:
            if day['total_sales'] > 0:
                day['average_ticket'] = day['total_revenue'] / day['total_sales']
            else:
                day['average_ticket'] = 0
        
        page = self.paginate_queryset(daily_sales)
        if page is not None:
            serializer = DailySalesSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = DailySalesSerializer(daily_sales, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Obtener estadísticas de ventas"""
        user = request.user
        queryset = self.get_queryset()
        
        # Ventas de hoy
        today = timezone.now().date()
        today_sales = queryset.filter(created_at__date=today)
        total_sales_today = today_sales.count()
        total_revenue_today = today_sales.aggregate(
            total=models.Sum('total')
        )['total'] or 0
        total_profit_today = today_sales.aggregate(
            total=models.Sum('total_items__total_profit')
        )['total'] or 0
        
        # Ventas del mes
        month_start = timezone.now().replace(day=1)
        month_sales = queryset.filter(created_at__gte=month_start)
        total_sales_month = month_sales.count()
        total_revenue_month = month_sales.aggregate(
            total=models.Sum('total')
        )['total'] or 0
        total_profit_month = month_sales.aggregate(
            total=models.Sum('total_items__total_profit')
        )['total'] or 0
        
        # Ticket promedio
        if total_sales_month > 0:
            average_ticket = total_revenue_month / total_sales_month
        else:
            average_ticket = 0
        
        # Top productos
        from products.models import Product
        top_products = SaleItem.objects.filter(
            sale__in=month_sales
        ).values(
            'product', 'product__name'
        ).annotate(
            total_quantity=models.Sum('quantity'),
            total_revenue=models.Sum('total_price')
        ).order_by('-total_revenue')[:10]
        
        top_products_data = [
            {
                'product_id': p['product'],
                'name': p['product__name'],
                'total_quantity': p['total_quantity'],
                'total_revenue': float(p['total_revenue'] or 0)
            }
            for p in top_products
        ]
        
        # Ventas por método de pago
        sales_by_payment = queryset.filter(
            created_at__gte=month_start
        ).values('payment_method').annotate(
            count=models.Count('id'),
            total=models.Sum('total')
        )
        
        payment_methods_data = [
            {
                'payment_method': p['payment_method'],
                'count': p['count'],
                'total': float(p['total'] or 0)
            }
            for p in sales_by_payment
        ]
        
        return Response({
            'total_sales_today': total_sales_today,
            'total_revenue_today': float(total_revenue_today),
            'total_profit_today': float(total_profit_today),
            'total_sales_month': total_sales_month,
            'total_revenue_month': float(total_revenue_month),
            'total_profit_month': float(total_profit_month),
            'average_ticket': float(average_ticket),
            'top_products': top_products_data,
            'sales_by_payment_method': payment_methods_data
        })
    
    @action(detail=False, methods=['get'])
    def by_product(self, request):
        """Obtener ventas por producto"""
        product_id = request.query_params.get('product_id')
        
        if not product_id:
            return Response({'error': 'Se requiere product_id'}, status=400)
        
        queryset = SaleItem.objects.filter(
            sale__in=self.get_queryset(),
            product_id=product_id
        )
        
        # Filtros de fecha
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        
        if date_from:
            queryset = queryset.filter(sale__created_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(sale__created_at__date__lte=date_to)
        
        # Agregar datos
        product_sales = queryset.aggregate(
            total_quantity=models.Sum('quantity'),
            total_revenue=models.Sum('total_price'),
            total_profit=models.Sum('total_profit')
        )
        
        data = {
            'product_id': int(product_id),
            'total_quantity': product_sales['total_quantity'] or 0,
            'total_revenue': float(product_sales['total_revenue'] or 0),
            'total_profit': float(product_sales['total_profit'] or 0)
        }
        
        return Response(data)
    
    @action(detail=False, methods=['get'])
    def recent(self, request):
        """Obtener ventas recientes"""
        queryset = self.get_queryset().order_by('-created_at')[:20]
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = SaleListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = SaleListSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def receipt(self, request, pk=None):
        """Obtener boleta de venta"""
        sale = self.get_object()
        
        # Verificar que la venta pertenece a la empresa del usuario
        if (request.user.company and 
            sale.branch.company != request.user.company and 
            not request.user.is_superuser):
            return Response({'error': 'Acceso denegado'}, status=403)
        
        # Datos de la boleta
        receipt_data = {
            'sale_id': sale.id,
            'branch_name': sale.branch.name,
            'seller': sale.user.username,
            'items': [
                {
                    'product_name': item.product.name,
                    'quantity': item.quantity,
                    'unit_price': float(item.unit_price),
                    'total_price': float(item.total_price)
                }
                for item in sale.items.all()
            ],
            'total': float(sale.total),
            'payment_method': sale.get_payment_method_display(),
            'cash_received': float(sale.cash_received or 0),
            'change': float(sale.change or 0),
            'created_at': sale.created_at
        }
        
        return Response(receipt_data)
