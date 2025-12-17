from rest_framework import serializers
from django.db import models
from .models import Branch, Inventory, InventoryMovement


class BranchSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Branch"""
    company_name = serializers.CharField(source='company.name', read_only=True)
    total_products = serializers.SerializerMethodField()
    total_inventory_value = serializers.SerializerMethodField()
    
    class Meta:
        model = Branch
        fields = [
            'id', 'name', 'address', 'phone', 'email', 
            'company', 'company_name', 'is_active', 'created_at',
            'total_products', 'total_inventory_value'
        ]
        read_only_fields = ['id', 'created_at']
    
    def get_total_products(self, obj):
        return Inventory.objects.filter(branch=obj).count()
    
    def get_total_inventory_value(self, obj):
        total = Inventory.objects.filter(branch=obj).aggregate(
            total=models.Sum(models.F('stock') * models.F('product__price'))
        )['total'] or 0
        return total


class BranchCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear sucursales"""
    
    class Meta:
        model = Branch
        fields = ['name', 'address', 'phone', 'email']
    
    def validate_name(self, value):
        # Verificar que el nombre no exista en la misma empresa
        company = self.context.get('company')
        if company and Branch.objects.filter(name=value, company=company).exists():
            raise serializers.ValidationError('Ya existe una sucursal con este nombre en tu empresa')
        return value


class BranchUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualizar sucursales"""
    
    class Meta:
        model = Branch
        fields = ['name', 'address', 'phone', 'email', 'is_active']


class InventoryItemSerializer(serializers.ModelSerializer):
    """Serializer para items de inventario"""
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    product_category = serializers.CharField(source='product.category', read_only=True)
    product_price = serializers.DecimalField(source='product.price', max_digits=10, decimal_places=2, read_only=True)
    branch_name = serializers.CharField(source='branch.name', read_only=True)
    stock_status = serializers.CharField(read_only=True)
    needs_reorder = serializers.BooleanField(read_only=True)
    inventory_value = serializers.SerializerMethodField()
    
    class Meta:
        model = Inventory
        fields = [
            'id', 'branch', 'branch_name', 'product', 'product_name', 
            'product_sku', 'product_category', 'product_price', 'stock',
            'reorder_point', 'stock_status', 'needs_reorder', 'last_updated',
            'created_at', 'inventory_value'
        ]
        read_only_fields = ['id', 'created_at', 'last_updated']
    
    def get_inventory_value(self, obj):
        return obj.stock * obj.product.price


class InventoryCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear inventario"""
    
    class Meta:
        model = Inventory
        fields = ['branch', 'product', 'stock', 'reorder_point']
    
    def validate_stock(self, value):
        from accounts.validators import validate_stock_quantity
        validate_stock_quantity(value)
        return value
    
    def validate_reorder_point(self, value):
        from accounts.validators import validate_stock_quantity
        validate_stock_quantity(value, allow_negative=False)
        return value


class InventoryUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualizar inventario"""
    
    class Meta:
        model = Inventory
        fields = ['stock', 'reorder_point']
    
    def validate_stock(self, value):
        from accounts.validators import validate_stock_quantity
        validate_stock_quantity(value)
        return value


class InventoryMovementSerializer(serializers.ModelSerializer):
    """Serializer para movimientos de inventario"""
    product_name = serializers.CharField(source='inventory.product.name', read_only=True)
    branch_name = serializers.CharField(source='inventory.branch.name', read_only=True)
    movement_type_display = serializers.CharField(source='get_movement_type_display', read_only=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = InventoryMovement
        fields = [
            'id', 'inventory', 'product_name', 'branch_name', 'movement_type',
            'movement_type_display', 'quantity', 'reference_type', 'reference_id',
            'notes', 'created_at', 'created_by', 'created_by_name'
        ]
        read_only_fields = ['id', 'created_at']


class InventoryMovementCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear movimientos de inventario"""
    
    class Meta:
        model = InventoryMovement
        fields = ['inventory', 'movement_type', 'quantity', 'reference_type', 'reference_id', 'notes']
    
    def validate_quantity(self, value):
        if value == 0:
            raise serializers.ValidationError('La cantidad no puede ser cero')
        return value
    
    def validate(self, attrs):
        inventory = attrs.get('inventory')
        movement_type = attrs.get('movement_type')
        quantity = attrs.get('quantity')
        
        if inventory and movement_type and quantity:
            # Validaciones específicas por tipo de movimiento
            if movement_type in ['salida', 'perdida'] and quantity > 0:
                # Las salidas deben ser negativas para reducir stock
                attrs['quantity'] = -quantity
            
            # Verificar stock disponible para salidas
            if movement_type in ['salida', 'perdida']:
                current_stock = inventory.stock
                if abs(quantity) > current_stock:
                    raise serializers.ValidationError(
                        f'Stock insuficiente. Disponible: {current_stock}, Solicitado: {abs(quantity)}'
                    )
        
        return attrs


class LowStockSerializer(serializers.Serializer):
    """Serializer para productos con stock bajo"""
    product_id = serializers.IntegerField()
    sku = serializers.CharField()
    name = serializers.CharField()
    category = serializers.CharField()
    current_stock = serializers.IntegerField()
    reorder_point = serializers.IntegerField()
    branch_name = serializers.CharField()
    branch_id = serializers.IntegerField()
    stock_value = serializers.DecimalField(max_digits=15, decimal_places=2)


class InventoryAdjustmentSerializer(serializers.Serializer):
    """Serializer para ajustes de inventario"""
    inventory_id = serializers.IntegerField()
    new_stock = serializers.IntegerField()
    reason = serializers.CharField(max_length=255)
    
    def validate_inventory_id(self, value):
        company = self.context.get('company')
        from inventory.models import Inventory
        if not Inventory.objects.filter(id=value, branch__company=company).exists():
            raise serializers.ValidationError('Inventario no encontrado')
        return value
    
    def validate_new_stock(self, value):
        from accounts.validators import validate_stock_quantity
        validate_stock_quantity(value)
        return value


class InventoryStatsSerializer(serializers.Serializer):
    """Serializer para estadísticas de inventario"""
    total_branches = serializers.IntegerField()
    total_products = serializers.IntegerField()
    total_inventory_value = serializers.DecimalField(max_digits=15, decimal_places=2)
    low_stock_products = serializers.IntegerField()
    out_of_stock_products = serializers.IntegerField()
    category_distribution = serializers.ListField(
        child=serializers.DictField()
    )
