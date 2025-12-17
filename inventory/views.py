from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import models
from django.utils import timezone

from .models import Branch, Inventory, InventoryMovement
from .serializers import (
    BranchSerializer, BranchCreateSerializer, BranchUpdateSerializer,
    InventoryItemSerializer, InventoryCreateSerializer, InventoryUpdateSerializer,
    InventoryMovementSerializer, InventoryMovementCreateSerializer,
    LowStockSerializer, InventoryAdjustmentSerializer, InventoryStatsSerializer
)

from accounts.permissions import CanManageInventory, CanViewInventory, IsOwnerOrSuperAdmin


class BranchViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de sucursales"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return BranchCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return BranchUpdateSerializer
        return BranchSerializer
    

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [permissions.IsAuthenticated, CanManageInventory]
        else:
            permission_classes = [permissions.IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Filtrar sucursales por empresa del usuario actual"""
        user = self.request.user
        
        if user.is_superuser or user.role == 'super_admin':
            return Branch.objects.all()
        elif user.company:
            return Branch.objects.filter(company=user.company, is_active=True)
        else:
            return Branch.objects.none()
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['company'] = self.request.user.company
        return context
    
    def perform_create(self, serializer):
        """Crear sucursal asociada a la empresa del usuario"""
        serializer.save(company=self.request.user.company)
    
    @action(detail=True, methods=['get'])
    def inventory(self, request, pk=None):
        """Obtener inventario de una sucursal específica"""
        branch = self.get_object()
        
        queryset = Inventory.objects.filter(
            branch=branch,
            branch__company=request.user.company
        ).select_related('product').order_by('product__name')
        
        # Aplicar filtros
        category = request.query_params.get('category')
        if category:
            queryset = queryset.filter(product__category=category)
        
        low_stock_only = request.query_params.get('low_stock')
        if low_stock_only == 'true':
            queryset = queryset.filter(stock__lte=models.F('reorder_point'))
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = InventoryItemSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = InventoryItemSerializer(queryset, many=True)
        return Response(serializer.data)


class InventoryViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de inventario"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return InventoryCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return InventoryUpdateSerializer
        return InventoryItemSerializer
    

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update']:
            permission_classes = [permissions.IsAuthenticated, CanManageInventory]
        else:
            permission_classes = [permissions.IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Filtrar inventario por empresa del usuario actual"""
        user = self.request.user
        
        if user.is_superuser or user.role == 'super_admin':
            return Inventory.objects.all()
        elif user.company:
            return Inventory.objects.filter(branch__company=user.company)
        else:
            return Inventory.objects.none()
    
    @action(detail=False, methods=['get'])
    def low_stock(self, request):
        """Obtener productos con stock bajo"""
        queryset = self.get_queryset().filter(
            stock__lte=models.F('reorder_point')
        ).select_related('product', 'branch')
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = LowStockSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = LowStockSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def adjust(self, request):
        """Ajustar inventario"""
        serializer = InventoryAdjustmentSerializer(
            data=request.data,
            context={'company': request.user.company}
        )
        
        if serializer.is_valid():
            inventory_id = serializer.validated_data['inventory_id']
            new_stock = serializer.validated_data['new_stock']
            reason = serializer.validated_data['reason']
            
            inventory = Inventory.objects.get(id=inventory_id)
            old_stock = inventory.stock
            inventory.stock = new_stock
            inventory.save()
            
            # Crear movimiento de inventario
            quantity = new_stock - old_stock
            InventoryMovement.objects.create(
                inventory=inventory,
                movement_type='ajuste',
                quantity=abs(quantity),
                reference_type='adjustment',
                reference_id=str(inventory.id),
                notes=f'Ajuste: {reason}',
                created_by=request.user
            )
            
            return Response({
                'message': 'Inventario ajustado exitosamente',
                'old_stock': old_stock,
                'new_stock': new_stock,
                'difference': quantity
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def by_branch(self, request):
        """Obtener inventario agrupado por sucursal"""
        branch_id = request.query_params.get('branch_id')
        
        if not branch_id:
            return Response({'error': 'Se requiere branch_id'}, status=400)
        
        queryset = self.get_queryset().filter(branch_id=branch_id)
        
        # Agrupar por categoría
        from collections import defaultdict
        category_data = defaultdict(list)
        
        for item in queryset.select_related('product', 'branch'):
            category_data[item.product.category].append({
                'product_id': item.product.id,
                'sku': item.product.sku,
                'name': item.product.name,
                'stock': item.stock,
                'reorder_point': item.reorder_point,
                'needs_reorder': item.stock <= item.reorder_point
            })
        
        return Response(dict(category_data))


class InventoryMovementViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de movimientos de inventario"""
    serializer_class = InventoryMovementSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Filtrar movimientos por empresa del usuario actual"""
        user = self.request.user
        
        if user.is_superuser or user.role == 'super_admin':
            return InventoryMovement.objects.all()
        elif user.company:
            return InventoryMovement.objects.filter(
                inventory__branch__company=user.company
            )
        else:
            return InventoryMovement.objects.none()
    
    def get_serializer_class(self):
        if self.action == 'create':
            return InventoryMovementCreateSerializer
        return InventoryMovementSerializer
    

    def get_permissions(self):
        if self.action == 'create':
            permission_classes = [permissions.IsAuthenticated, CanManageInventory]
        else:
            permission_classes = [permissions.IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['user'] = self.request.user
        return context
    
    def perform_create(self, serializer):
        """Crear movimiento asociado al usuario actual"""
        serializer.save(created_by=self.request.user)
    
    @action(detail=False, methods=['get'])
    def recent(self, request):
        """Obtener movimientos recientes"""
        queryset = self.get_queryset().order_by('-created_at')[:50]
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def by_product(self, request):
        """Obtener movimientos por producto"""
        product_id = request.query_params.get('product_id')
        
        if not product_id:
            return Response({'error': 'Se requiere product_id'}, status=400)
        
        queryset = self.get_queryset().filter(inventory__product_id=product_id)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Obtener estadísticas de inventario"""
        queryset = self.get_queryset()
        
        total_branches = queryset.values('inventory__branch').distinct().count()
        total_products = queryset.values('inventory__product').distinct().count()
        
        # Valor total del inventario
        from products.models import Product
        total_inventory_value = queryset.aggregate(
            total=models.Sum(
                models.F('inventory__stock') * models.F('inventory__product__price')
            )
        )['total'] or 0
        
        # Productos con stock bajo
        low_stock_count = queryset.filter(
            inventory__stock__lte=models.F('inventory__reorder_point')
        ).values('inventory__product').distinct().count()
        
        # Productos sin stock
        out_of_stock_count = queryset.filter(
            inventory__stock=0
        ).values('inventory__product').distinct().count()
        
        # Distribución por categoría
        category_distribution = queryset.values(
            'inventory__product__category'
        ).annotate(
            count=models.Count('inventory__product', distinct=True),
            total_value=models.Sum(
                models.F('inventory__stock') * models.F('inventory__product__price')
            )
        )
        
        return Response({
            'total_branches': total_branches,
            'total_products': total_products,
            'total_inventory_value': float(total_inventory_value),
            'low_stock_products': low_stock_count,
            'out_of_stock_products': out_of_stock_count,
            'category_distribution': list(category_distribution)
        })
