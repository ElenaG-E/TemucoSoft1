from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Cart, CartItem, Payment
from .serializers import (
    CartSerializer, CartCreateSerializer, CartItemSerializer,
    PaymentSerializer, PaymentCreateSerializer, PaymentUpdateSerializer,
    CartStatsSerializer, PaymentStatsSerializer
)

User = get_user_model()


class CartViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de carritos de compra"""
    serializer_class = CartSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Obtener carrito del usuario actual"""
        user = self.request.user
        
        if user.is_authenticated:
            return Cart.objects.filter(user=user)
        else:
            # Para usuarios no autenticados, usar session_key
            session_key = self.request.session.session_key
            if session_key:
                return Cart.objects.filter(session_key=session_key)
            return Cart.objects.none()
    
    def get_serializer_class(self):
        if self.action == 'create':
            return CartCreateSerializer
        return CartSerializer
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['user'] = self.request.user
        return context
    
    def perform_create(self, serializer):
        """Crear carrito asociado al usuario o sesión"""
        user = self.request.user
        if user.is_authenticated:
            serializer.save(user=user)
        else:
            # Asegurar que existe una session_key
            if not self.request.session.session_key:
                self.request.session.create()
            serializer.save(session_key=self.request.session.session_key)
    
    @action(detail=True, methods=['post'])
    def add_item(self, request, pk=None):
        """Agregar item al carrito"""
        cart = self.get_object()
        
        product_id = request.data.get('product_id')
        quantity = request.data.get('quantity', 1)
        
        if not product_id:
            return Response({'error': 'Se requiere product_id'}, status=400)
        
        try:
            from products.models import Product
            product = Product.objects.get(id=product_id, is_active=True)
        except Product.DoesNotExist:
            return Response({'error': 'Producto no encontrado'}, status=404)
        
        # Verificar que el producto esté disponible
        if not product.is_active:
            return Response({'error': 'Producto no disponible'}, status=400)
        
        # Verificar stock disponible
        from inventory.models import Inventory
        try:
            inventory = Inventory.objects.get(
                product=product,
                branch__company=request.user.company if request.user.is_authenticated else None
            )
            if inventory.stock < quantity:
                return Response({
                    'error': f'Stock insuficiente. Disponible: {inventory.stock}'
                }, status=400)
        except Inventory.DoesNotExist:
            return Response({'error': 'Producto sin inventario'}, status=400)
        
        # Agregar o actualizar item en el carrito
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={'quantity': quantity}
        )
        
        if not created:
            cart_item.quantity += quantity
            cart_item.save()
        
        serializer = CartSerializer(cart)
        return Response({
            'message': 'Producto agregado al carrito',
            'cart': serializer.data
        })
    
    @action(detail=True, methods=['post'])
    def remove_item(self, request, pk=None):
        """Remover item del carrito"""
        cart = self.get_object()
        
        item_id = request.data.get('item_id')
        
        if not item_id:
            return Response({'error': 'Se requiere item_id'}, status=400)
        
        try:
            cart_item = CartItem.objects.get(id=item_id, cart=cart)
            cart_item.delete()
            
            serializer = CartSerializer(cart)
            return Response({
                'message': 'Producto removido del carrito',
                'cart': serializer.data
            })
        except CartItem.DoesNotExist:
            return Response({'error': 'Item no encontrado'}, status=404)
    
    @action(detail=True, methods=['post'])
    def update_item(self, request, pk=None):
        """Actualizar cantidad de item en el carrito"""
        cart = self.get_object()
        
        item_id = request.data.get('item_id')
        quantity = request.data.get('quantity')
        
        if not item_id or quantity is None:
            return Response({'error': 'Se requiere item_id y quantity'}, status=400)
        
        try:
            cart_item = CartItem.objects.get(id=item_id, cart=cart)
            
            if quantity <= 0:
                cart_item.delete()
                message = 'Producto removido del carrito'
            else:
                cart_item.quantity = quantity
                cart_item.save()
                message = 'Cantidad actualizada'
            
            serializer = CartSerializer(cart)
            return Response({
                'message': message,
                'cart': serializer.data
            })
        except CartItem.DoesNotExist:
            return Response({'error': 'Item no encontrado'}, status=404)
    
    @action(detail=True, methods=['post'])
    def clear(self, request, pk=None):
        """Vaciar carrito"""
        cart = self.get_object()
        cart.items.all().delete()
        
        serializer = CartSerializer(cart)
        return Response({
            'message': 'Carrito vaciado',
            'cart': serializer.data
        })
    
    @action(detail=True, methods=['post'])
    def checkout(self, request, pk=None):
        """Procesar checkout del carrito"""
        cart = self.get_object()
        
        if not cart.items.exists():
            return Response({'error': 'El carrito está vacío'}, status=400)
        

        # Crear pedido basado en el carrito
        customer_data = {
            'customer_name': request.data.get('customer_name'),
            'customer_email': request.data.get('customer_email'),
            'customer_phone': request.data.get('customer_phone'),
            'customer_address': request.data.get('customer_address'),
        }
        
        if not all([customer_data['customer_name'], customer_data['customer_email']]):
            return Response({
                'error': 'Se requiere nombre y email del cliente'
            }, status=400)
        
        # Crear pedido
        from orders.models import Order, OrderItem
        
        # Determinar si el usuario tiene una empresa para asociar el pedido
        if hasattr(request.user, 'company') and request.user.company:
            # Pedido para empresa existente
            order = Order.objects.create(**customer_data)
        else:
            # Pedido general (sin empresa específica)
            order = Order.objects.create(**customer_data)
        
        # Crear items del pedido
        for cart_item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=cart_item.product,
                quantity=cart_item.quantity,
                unit_price=cart_item.product.price
            )
        
        # Vaciar carrito
        cart.items.all().delete()
        
        return Response({
            'message': 'Pedido creado exitosamente',
            'order_id': order.id,
            'order_number': order.order_number
        })


class PaymentViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de pagos"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return PaymentCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return PaymentUpdateSerializer
        return PaymentSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update']:
            permission_classes = [permissions.IsAuthenticated]
        else:
            permission_classes = [permissions.IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Filtrar pagos según el rol del usuario"""
        user = self.request.user
        
        if user.is_superuser or user.role == 'super_admin':
            return Payment.objects.all()
        elif user.company:
            return Payment.objects.filter(order__created_at__gte=user.company.created_at)
        else:
            return Payment.objects.none()
    
    @action(detail=True, methods=['post'])
    def process(self, request, pk=None):
        """Procesar pago"""
        payment = self.get_object()
        
        # Verificar que el pago esté pendiente
        if payment.status != 'pendiente':
            return Response(
                {'error': 'Solo se pueden procesar pagos pendientes'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Simular procesamiento de pago
        import random
        
        # 90% de éxito
        if random.random() < 0.9:
            payment.status = 'completado'
            payment.transaction_id = f"TXN_{payment.id}_{timezone.now().strftime('%Y%m%d%H%M%S')}"
            payment.save()
            
            # Actualizar estado del pedido
            if payment.order:
                payment.order.status = 'confirmado'
                payment.order.save()
            
            return Response({
                'message': 'Pago procesado exitosamente',
                'transaction_id': payment.transaction_id
            })
        else:
            payment.status = 'fallido'
            payment.save()
            
            return Response({
                'error': 'El pago falló',
                'transaction_id': None
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Obtener estadísticas de pagos"""
        user = request.user
        queryset = self.get_queryset()
        
        # Filtros de fecha
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        
        if date_from:
            queryset = queryset.filter(payment_date__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(payment_date__date__lte=date_to)
        
        total_payments = queryset.count()
        completed_payments = queryset.filter(status='completado').count()
        pending_payments = queryset.filter(status='pendiente').count()
        failed_payments = queryset.filter(status='fallido').count()
        
        total_amount = queryset.aggregate(
            total=models.Sum('amount')
        )['total'] or 0
        
        # Pagos por período
        today = timezone.now().date()
        payments_today = queryset.filter(payment_date__date=today).count()
        
        week_start = today - timezone.timedelta(days=today.weekday())
        payments_this_week = queryset.filter(payment_date__date__gte=week_start).count()
        
        month_start = timezone.now().replace(day=1)
        payments_this_month = queryset.filter(payment_date__gte=month_start).count()
        
        # Ticket promedio
        if completed_payments > 0:
            completed_amount = queryset.filter(status='completado').aggregate(
                total=models.Sum('amount')
            )['total'] or 0
            average_payment = completed_amount / completed_payments
        else:
            average_payment = 0
        
        # Métodos de pago
        payment_methods = queryset.values('payment_method').annotate(
            count=models.Count('id'),
            total=models.Sum('amount')
        )
        
        payment_methods_data = [
            {
                'payment_method': pm['payment_method'],
                'count': pm['count'],
                'total': float(pm['total'] or 0)
            }
            for pm in payment_methods
        ]
        
        return Response({
            'total_payments': total_payments,
            'completed_payments': completed_payments,
            'pending_payments': pending_payments,
            'failed_payments': failed_payments,
            'total_amount': float(total_amount),
            'payments_today': payments_today,
            'payments_this_week': payments_this_week,
            'payments_this_month': payments_this_month,
            'average_payment': float(average_payment),
            'payment_methods': payment_methods_data
        })
    
    @action(detail=False, methods=['get'])
    def recent(self, request):
        """Obtener pagos recientes"""
        queryset = self.get_queryset().order_by('-payment_date')[:20]
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = PaymentSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = PaymentSerializer(queryset, many=True)
        return Response(serializer.data)
