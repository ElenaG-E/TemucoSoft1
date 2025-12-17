from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import models
from django.utils import timezone

from .models import Product
from .serializers import (
    ProductSerializer, ProductListSerializer, ProductCreateSerializer,
    ProductUpdateSerializer, ProductStockSerializer, ProductLowStockSerializer
)

from accounts.permissions import CanManageInventory, CanModifyPrices, IsOwnerOrSuperAdmin


class ProductViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de productos"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ProductListSerializer
        elif self.action == 'create':
            return ProductCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ProductUpdateSerializer
        return ProductSerializer
    

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [permissions.IsAuthenticated, CanManageInventory]
        else:
            permission_classes = [permissions.IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Filtrar productos por empresa del usuario actual"""
        user = self.request.user
        
        if user.is_superuser or user.role == 'super_admin':
            return Product.objects.all()
        elif user.company:
            return Product.objects.filter(company=user.company, is_active=True)
        else:
            return Product.objects.none()
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['company'] = self.request.user.company
        return context
    
    def perform_create(self, serializer):
        """Crear producto asociado a la empresa del usuario"""
        serializer.save(company=self.request.user.company)
    
    @action(detail=False, methods=['get'])
    def categories(self, request):
        """Obtener lista de categorías de productos"""
        queryset = self.get_queryset()
        categories = queryset.values_list('category', flat=True).distinct().order_by('category')
        return Response(list(categories))
    
    @action(detail=False, methods=['get'])
    def low_stock(self, request):
        """Obtener productos con stock bajo"""
        user = request.user
        
        if user.is_superuser or user.role == 'super_admin':
            queryset = Product.objects.filter(is_active=True)
        elif user.company:
            queryset = Product.objects.filter(company=user.company, is_active=True)
        else:
            return Response([])
        
        # Obtener productos con stock bajo
        from inventory.models import Inventory
        low_stock_products = Inventory.objects.filter(
            stock__lte=models.F('reorder_point'),
            product__in=queryset
        ).select_related('product', 'branch')
        
        serializer = ProductLowStockSerializer(low_stock_products, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def bulk_create(self, request):
        """Crear múltiples productos de una vez"""
        serializer = ProductCreateSerializer(
            data=request.data.get('products', []),
            many=True,
            context={'company': request.user.company}
        )
        
        if serializer.is_valid():
            created_products = []
            for product_data in serializer.validated_data:
                product = Product.objects.create(
                    company=request.user.company,
                    **product_data
                )
                created_products.append(product.id)
            
            return Response({
                'message': f'{len(created_products)} productos creados exitosamente',
                'created_ids': created_products
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def search(self, request):
        """Buscar productos por SKU o nombre"""
        query = request.query_params.get('q', '')
        
        if not query:
            return Response([])
        
        queryset = self.get_queryset()
        
        # Buscar por SKU o nombre
        products = queryset.filter(
            models.Q(sku__icontains=query) | 
            models.Q(name__icontains=query)
        )[:20]  # Limitar resultados
        
        serializer = ProductListSerializer(products, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def stock(self, request, pk=None):
        """Obtener stock de un producto específico"""
        product = self.get_object()
        
        from inventory.models import Inventory
        inventory_items = Inventory.objects.filter(
            product=product,
            branch__company=request.user.company
        ).select_related('branch')
        
        data = []
        for inv in inventory_items:
            data.append({
                'branch_id': inv.branch.id,
                'branch_name': inv.branch.name,
                'stock': inv.stock,
                'reorder_point': inv.reorder_point,
                'needs_reorder': inv.stock <= inv.reorder_point
            })
        
        return Response(data)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Obtener estadísticas de productos"""
        queryset = self.get_queryset()
        
        total_products = queryset.count()
        products_by_category = queryset.values('category').annotate(
            count=models.Count('id')
        )
        
        # Productos con stock bajo
        from inventory.models import Inventory
        low_stock_count = Inventory.objects.filter(
            product__in=queryset,
            stock__lte=models.F('reorder_point')
        ).values('product').distinct().count()
        
        # Productos sin stock
        out_of_stock_count = Inventory.objects.filter(
            product__in=queryset,
            stock=0
        ).values('product').distinct().count()
        
        # Valor total del inventario
        total_value = queryset.aggregate(
            total=models.Sum(models.F('price') * models.Subquery(
                Inventory.objects.filter(
                    product=models.OuterRef('id')
                ).values('product').annotate(
                    total_stock=models.Sum('stock')
                ).values('total_stock')[:1]
            ))
        )['total'] or 0
        
        return Response({
            'total_products': total_products,
            'products_by_category': list(products_by_category),
            'low_stock_products': low_stock_count,
            'out_of_stock_products': out_of_stock_count,
            'total_inventory_value': float(total_value)
        })
