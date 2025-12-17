from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import models
from django.utils import timezone

from .models import Supplier, Purchase, PurchaseItem
from .serializers import (
    SupplierSerializer, SupplierCreateSerializer, SupplierUpdateSerializer,
    PurchaseSerializer, PurchaseCreateSerializer, PurchaseUpdateSerializer,
    PurchaseListSerializer, SupplierStatsSerializer
)

from accounts.permissions import CanManageSuppliers, IsOwnerOrSuperAdmin


class SupplierViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de proveedores"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return SupplierCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return SupplierUpdateSerializer
        return SupplierSerializer
    

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [permissions.IsAuthenticated, CanManageSuppliers]
        else:
            permission_classes = [permissions.IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Filtrar proveedores por empresa del usuario actual"""
        user = self.request.user
        
        if user.is_superuser or user.role == 'super_admin':
            return Supplier.objects.all()
        elif user.company:
            return Supplier.objects.filter(company=user.company, is_active=True)
        else:
            return Supplier.objects.none()
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['company'] = self.request.user.company
        return context
    
    def perform_create(self, serializer):
        """Crear proveedor asociado a la empresa del usuario"""
        serializer.save(company=self.request.user.company)
    
    @action(detail=True, methods=['get'])
    def purchases(self, request, pk=None):
        """Obtener compras de un proveedor"""
        supplier = self.get_object()
        
        queryset = Purchase.objects.filter(
            supplier=supplier,
            supplier__company=request.user.company
        ).select_related('created_by').order_by('-created_at')
        
        # Aplicar filtros
        status_filter = request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = PurchaseListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = PurchaseListSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Obtener estadísticas de proveedores"""
        user = request.user
        
        if user.is_superuser or user.role == 'super_admin':
            queryset = Supplier.objects.all()
        elif user.company:
            queryset = Supplier.objects.filter(company=user.company)
        else:
            return Response({})
        
        total_suppliers = queryset.count()
        active_suppliers = queryset.filter(is_active=True).count()
        
        # Estadísticas de compras
        from .models import Purchase
        if user.company:
            purchases = Purchase.objects.filter(supplier__company=user.company)
        else:
            purchases = Purchase.objects.all()
        
        total_purchases = purchases.count()
        total_spent = purchases.aggregate(
            total=models.Sum('total_amount')
        )['total'] or 0
        
        pending_purchases = purchases.filter(status='pendiente').count()
        
        # Top proveedores por compras
        top_suppliers = queryset.annotate(
            total_purchases=models.Count('purchases'),
            total_spent=models.Sum('purchases__total_amount')
        ).order_by('-total_spent')[:5]
        
        top_suppliers_data = [
            {
                'name': s.name,
                'total_purchases': s.total_purchases or 0,
                'total_spent': float(s.total_spent or 0)
            }
            for s in top_suppliers
        ]
        
        return Response({
            'total_suppliers': total_suppliers,
            'active_suppliers': active_suppliers,
            'total_purchases': total_purchases,
            'total_spent': float(total_spent),
            'pending_purchases': pending_purchases,
            'top_suppliers': top_suppliers_data
        })


class PurchaseViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de compras"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return PurchaseCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return PurchaseUpdateSerializer
        elif self.action == 'list':
            return PurchaseListSerializer
        return PurchaseSerializer
    

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update']:
            permission_classes = [permissions.IsAuthenticated, CanManageSuppliers]
        else:
            permission_classes = [permissions.IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Filtrar compras por empresa del usuario actual"""
        user = self.request.user
        
        if user.is_superuser or user.role == 'super_admin':
            return Purchase.objects.all()
        elif user.company:
            return Purchase.objects.filter(supplier__company=user.company)
        else:
            return Purchase.objects.none()
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['user'] = self.request.user
        return context
    
    def perform_create(self, serializer):
        """Crear compra asociada al usuario actual"""
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def receive(self, request, pk=None):
        """Recibir compra y actualizar inventario"""
        purchase = self.get_object()
        
        # Verificar que la compra esté en estado pendiente
        if purchase.status != 'pendiente':
            return Response(
                {'error': 'Solo se pueden recibir compras en estado pendiente'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Actualizar inventario
        from inventory.models import Inventory, InventoryMovement
        
        for item in purchase.items.all():
            # Obtener o crear registro de inventario
            inventory, created = Inventory.objects.get_or_create(
                branch__company=purchase.supplier.company,
                product=item.product,
                defaults={
                    'stock': 0,
                    'reorder_point': 10  # Valor por defecto
                }
            )
            
            # Actualizar stock
            inventory.stock += item.quantity
            inventory.save()
            
            # Crear movimiento de inventario
            InventoryMovement.objects.create(
                inventory=inventory,
                movement_type='entrada',
                quantity=item.quantity,
                reference_type='purchase',
                reference_id=str(purchase.id),
                notes=f'Recepción de compra {purchase.purchase_number}',
                created_by=request.user
            )
        
        # Actualizar estado de la compra
        purchase.status = 'recibido'
        purchase.save()
        
        return Response({'message': 'Compra recibida exitosamente'})
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancelar compra"""
        purchase = self.get_object()
        
        # Solo se pueden cancelar compras pendientes
        if purchase.status != 'pendiente':
            return Response(
                {'error': 'Solo se pueden cancelar compras en estado pendiente'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        purchase.status = 'cancelado'
        purchase.save()
        
        return Response({'message': 'Compra cancelada exitosamente'})
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Obtener compras pendientes"""
        queryset = self.get_queryset().filter(status='pendiente')
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = PurchaseListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = PurchaseListSerializer(queryset, many=True)
        return Response(serializer.data)
