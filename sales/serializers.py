from rest_framework import serializers
from django.db import models
from .models import Sale, SaleItem


class SaleItemSerializer(serializers.ModelSerializer):
    """Serializer para items de venta"""
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    unit_cost = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total_cost = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    total_profit = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    profit_margin = serializers.DecimalField(max_digits=5, decimal_places=2, read_only=True)
    
    class Meta:
        model = SaleItem
        fields = [
            'id', 'product', 'product_name', 'product_sku', 'quantity',
            'unit_price', 'total_price', 'unit_cost', 'total_cost',
            'total_profit', 'profit_margin'
        ]
        read_only_fields = ['id', 'total_price', 'total_cost', 'total_profit', 'profit_margin']


class SaleItemCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear items de venta"""
    
    class Meta:
        model = SaleItem
        fields = ['product', 'quantity', 'unit_price']
    
    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError('La cantidad debe ser mayor a cero')
        return value
    
    def validate_unit_price(self, value):
        from accounts.validators import validate_price_range
        validate_price_range(value)
        return value


class SaleSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Sale"""
    branch_name = serializers.CharField(source='branch.name', read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)
    items = SaleItemSerializer(many=True, read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display', read_only=True)
    total_items = serializers.IntegerField(read_only=True)
    total_profit = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    
    class Meta:
        model = Sale
        fields = [
            'id', 'branch', 'branch_name', 'user', 'user_name',
            'total', 'payment_method', 'payment_method_display',
            'cash_received', 'change', 'notes', 'created_at',
            'total_items', 'total_profit', 'items'
        ]
        read_only_fields = ['id', 'created_at', 'total', 'change', 'total_items', 'total_profit']


class SaleCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear ventas"""
    items = SaleItemCreateSerializer(many=True)
    
    class Meta:
        model = Sale
        fields = ['branch', 'payment_method', 'cash_received', 'notes', 'items']
    
    def validate_cash_received(self, value):
        payment_method = self.initial_data.get('payment_method')
        if payment_method == 'efectivo' and value <= 0:
            raise serializers.ValidationError('Debe especificar el monto recibido en efectivo')
        return value
    
    def create(self, validated_data):
        items_data = validated_data.pop('items')
        user = self.context.get('user')
        
        # Crear la venta
        sale = Sale.objects.create(
            user=user,
            **validated_data
        )
        
        # Crear items de venta y verificar stock
        total = 0
        for item_data in items_data:
            sale_item = SaleItem.objects.create(
                sale=sale,
                **item_data
            )
            total += sale_item.total_price
        
        sale.total = total
        
        # Calcular cambio si es pago en efectivo
        if sale.payment_method == 'efectivo' and sale.cash_received:
            sale.change = sale.cash_received - sale.total
        
        sale.save()
        
        # Actualizar inventario
        self._update_inventory(sale, items_data)
        
        return sale
    
    def _update_inventory(self, sale, items_data):
        """Actualiza el inventario después de una venta"""
        from inventory.models import Inventory, InventoryMovement
        from accounts.validators import validate_sale_against_inventory
        
        # Verificar stock disponible
        validate_sale_against_inventory(sale.items.all(), sale.branch)
        
        for item_data in items_data:
            try:
                inventory = Inventory.objects.get(
                    branch=sale.branch,
                    product=item_data['product']
                )
                
                # Reducir stock
                inventory.stock -= item_data['quantity']
                inventory.save()
                
                # Crear movimiento de inventario
                InventoryMovement.objects.create(
                    inventory=inventory,
                    movement_type='salida',
                    quantity=item_data['quantity'],
                    reference_type='sale',
                    reference_id=str(sale.id),
                    notes=f'Venta #{sale.id}',
                    created_by=sale.user
                )
                
            except Inventory.DoesNotExist:
                raise serializers.ValidationError(
                    f'No existe inventario para {item_data["product"].name} en {sale.branch.name}'
                )


class SaleListSerializer(serializers.ModelSerializer):
    """Serializer para listar ventas"""
    branch_name = serializers.CharField(source='branch.name', read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display', read_only=True)
    total_items = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Sale
        fields = [
            'id', 'branch_name', 'user_name', 'total', 'payment_method_display',
            'payment_method', 'created_at', 'total_items'
        ]


class SaleUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualizar ventas"""
    
    class Meta:
        model = Sale
        fields = ['notes']
    
    def validate(self, attrs):
        # Solo se pueden actualizar las notas de ventas
        return attrs


class DailySalesSerializer(serializers.Serializer):
    """Serializer para ventas diarias"""
    date = serializers.DateField()
    total_sales = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_profit = serializers.DecimalField(max_digits=12, decimal_places=2)
    average_ticket = serializers.DecimalField(max_digits=12, decimal_places=2)


class SalesStatsSerializer(serializers.Serializer):
    """Serializer para estadísticas de ventas"""
    total_sales_today = serializers.IntegerField()
    total_revenue_today = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_profit_today = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_sales_month = serializers.IntegerField()
    total_revenue_month = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_profit_month = serializers.DecimalField(max_digits=12, decimal_places=2)
    average_ticket = serializers.DecimalField(max_digits=12, decimal_places=2)
    top_products = serializers.ListField(
        child=serializers.DictField()
    )
    sales_by_payment_method = serializers.ListField(
        child=serializers.DictField()
    )


class ProductSalesSerializer(serializers.Serializer):
    """Serializer para ventas por producto"""
    product_id = serializers.IntegerField()
    product_name = serializers.CharField()
    total_quantity = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_profit = serializers.DecimalField(max_digits=12, decimal_places=2)
