from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import models
from django.utils import timezone
from django.db.models import Q

from .models import Order, OrderItem
from .serializers import (
    OrderSerializer, OrderCreateSerializer, OrderUpdateSerializer,
    OrderListSerializer, OrderStatsSerializer
)

from accounts.permissions import CanManageInventory, CanViewInventory, IsOwnerOrSuperAdmin


class OrderViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de pedidos"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return OrderCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return OrderUpdateSerializer
        elif self.action == 'list':
            return OrderListSerializer
        return OrderSerializer
    

    def get_permissions(self):
        from accounts.permissions import IsGerenteOrAdminCliente
        
        if self.action in ['update', 'partial_update']:
            permission_classes = [permissions.IsAuthenticated, IsGerenteOrAdminCliente]
        else:
            permission_classes = [permissions.IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Filtrar pedidos según el rol del usuario"""
        user = self.request.user
        
        if user.is_superuser or user.role == 'super_admin':
            return Order.objects.all()
        elif user.company:
            return Order.objects.filter(created_at__gte=user.company.created_at)
        else:
            return Order.objects.none()
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['user'] = self.request.user
        return context
    
    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """Confirmar pedido"""
        order = self.get_object()
        
        # Verificar que el pedido esté pendiente
        if order.status != 'pendiente':
            return Response(
                {'error': 'Solo se pueden confirmar pedidos pendientes'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Verificar stock disponible si hay usuario autenticado
        if request.user.is_authenticated and request.user.company:
            for item in order.items.all():
                from inventory.models import Inventory
                try:
                    inventory = Inventory.objects.get(
                        product=item.product,
                        branch__company=request.user.company
                    )
                    if inventory.stock < item.quantity:
                        return Response(
                            {'error': f'Stock insuficiente para {item.product.name}'},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                except Inventory.DoesNotExist:
                    return Response(
                        {'error': f'No hay inventario para {item.product.name}'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
        
        order.status = 'confirmado'
        order.save()
        
        return Response({'message': 'Pedido confirmado exitosamente'})
    
    @action(detail=True, methods=['post'])
    def ship(self, request, pk=None):
        """Enviar pedido"""
        order = self.get_object()
        
        if order.status != 'confirmado':
            return Response(
                {'error': 'Solo se pueden enviar pedidos confirmados'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        order.status = 'enviado'
        order.save()
        
        return Response({'message': 'Pedido enviado exitosamente'})
    
    @action(detail=True, methods=['post'])
    def deliver(self, request, pk=None):
        """Entregar pedido"""
        order = self.get_object()
        
        if order.status != 'enviado':
            return Response(
                {'error': 'Solo se pueden entregar pedidos enviados'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        order.status = 'entregado'
        order.save()
        
        return Response({'message': 'Pedido entregado exitosamente'})
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancelar pedido"""
        order = self.get_object()
        
        if order.status in ['enviado', 'entregado']:
            return Response(
                {'error': 'No se pueden cancelar pedidos enviados o entregados'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        order.status = 'cancelado'
        order.save()
        
        return Response({'message': 'Pedido cancelado exitosamente'})
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Obtener pedidos pendientes"""
        queryset = self.get_queryset().filter(status='pendiente')
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = OrderListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = OrderListSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Obtener estadísticas de pedidos"""
        user = request.user
        queryset = self.get_queryset()
        
        # Filtros de fecha
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)
        
        # Contadores por estado
        total_orders = queryset.count()
        pending_orders = queryset.filter(status='pendiente').count()
        confirmed_orders = queryset.filter(status='confirmado').count()
        shipped_orders = queryset.filter(status='enviado').count()
        delivered_orders = queryset.filter(status='entregado').count()
        cancelled_orders = queryset.filter(status='cancelado').count()
        
        # Ingresos totales
        total_revenue = queryset.aggregate(
            total=models.Sum('total')
        )['total'] or 0
        
        # Ticket promedio
        if total_orders > 0:
            average_order_value = total_revenue / total_orders
        else:
            average_order_value = 0
        
        # Pedidos por período
        today = timezone.now().date()
        orders_today = queryset.filter(created_at__date=today).count()
        
        week_start = today - timezone.timedelta(days=today.weekday())
        orders_this_week = queryset.filter(created_at__date__gte=week_start).count()
        
        month_start = timezone.now().replace(day=1)
        orders_this_month = queryset.filter(created_at__gte=month_start).count()
        
        return Response({
            'total_orders': total_orders,
            'pending_orders': pending_orders,
            'confirmed_orders': confirmed_orders,
            'shipped_orders': shipped_orders,
            'delivered_orders': delivered_orders,
            'cancelled_orders': cancelled_orders,
            'total_revenue': float(total_revenue),
            'average_order_value': float(average_order_value),
            'orders_today': orders_today,
            'orders_this_week': orders_this_week,
            'orders_this_month': orders_this_month
        })
    
    @action(detail=False, methods=['get'])
    def by_customer(self, request):
        """Obtener pedidos agrupados por cliente"""
        email = request.query_params.get('email')
        
        if not email:
            return Response({'error': 'Se requiere email'}, status=400)
        
        queryset = self.get_queryset().filter(customer_email=email)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = OrderListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = OrderListSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def recent(self, request):
        """Obtener pedidos recientes"""
        queryset = self.get_queryset().order_by('-created_at')[:20]
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = OrderListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = OrderListSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def invoice(self, request, pk=None):
        """Obtener factura de pedido"""
        order = self.get_object()
        
        # Datos de la factura
        invoice_data = {
            'order_id': order.id,
            'order_number': order.order_number,
            'customer': {
                'name': order.customer_name,
                'email': order.customer_email,
                'phone': order.customer_phone,
                'address': order.customer_address
            },
            'items': [
                {
                    'product_name': item.product.name,
                    'quantity': item.quantity,
                    'unit_price': float(item.unit_price),
                    'total_price': float(item.total_price)
                }
                for item in order.items.all()
            ],
            'total': float(order.total),
            'status': order.get_status_display(),
            'created_at': order.created_at,
            'updated_at': order.updated_at
        }
        
        return Response(invoice_data)
