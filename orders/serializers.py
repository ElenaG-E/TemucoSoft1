from rest_framework import serializers
from django.db import models
from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    """Serializer para items de pedido"""
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    
    class Meta:
        model = OrderItem
        fields = [
            'id', 'product', 'product_name', 'product_sku', 'quantity',
            'unit_price', 'total_price'
        ]
        read_only_fields = ['id', 'total_price']


class OrderItemCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear items de pedido"""
    
    class Meta:
        model = OrderItem
        fields = ['product', 'quantity', 'unit_price']
    
    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError('La cantidad debe ser mayor a cero')
        return value
    
    def validate_unit_price(self, value):
        from accounts.validators import validate_price_range
        validate_price_range(value)
        return value


class OrderSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Order"""
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)
    total_items = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Order
        fields = [
            'id', 'order_number', 'customer_name', 'customer_email',
            'customer_phone', 'customer_address', 'total', 'status',
            'status_display', 'notes', 'created_at', 'updated_at',
            'total_items', 'items'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'order_number', 'total']


class OrderCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear pedidos"""
    items = OrderItemCreateSerializer(many=True)
    
    class Meta:
        model = Order
        fields = [
            'customer_name', 'customer_email', 'customer_phone',
            'customer_address', 'notes', 'items'
        ]
    
    def validate_customer_email(self, value):
        from accounts.validators import validate_email_domain
        validate_email_domain(value)
        return value
    
    def validate_customer_phone(self, value):
        from accounts.validators import validate_phone_chile
        validate_phone_chile(value)
        return value
    
    def create(self, validated_data):
        items_data = validated_data.pop('items')
        
        # Crear el pedido (el número se genera automáticamente)
        order = Order.objects.create(**validated_data)
        
        # Crear items de pedido
        total = 0
        for item_data in items_data:
            order_item = OrderItem.objects.create(
                order=order,
                **item_data
            )
            total += order_item.total_price
        
        order.total = total
        order.save()
        
        return order


class OrderUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualizar pedidos"""
    
    class Meta:
        model = Order
        fields = ['status', 'notes']
    
    def validate_status(self, value):
        # Solo gerente y admin_cliente pueden cambiar status
        user = self.context.get('user')
        if user and user.role not in ['gerente', 'admin_cliente']:
            raise serializers.ValidationError('No tienes permisos para cambiar el estado de un pedido')
        return value


class OrderListSerializer(serializers.ModelSerializer):
    """Serializer para listar pedidos"""
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    total_items = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Order
        fields = [
            'id', 'order_number', 'customer_name', 'customer_email',
            'total', 'status', 'status_display', 'created_at',
            'total_items'
        ]


class OrderStatsSerializer(serializers.Serializer):
    """Serializer para estadísticas de pedidos"""
    total_orders = serializers.IntegerField()
    pending_orders = serializers.IntegerField()
    confirmed_orders = serializers.IntegerField()
    shipped_orders = serializers.IntegerField()
    delivered_orders = serializers.IntegerField()
    cancelled_orders = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=15, decimal_places=2)
    average_order_value = serializers.DecimalField(max_digits=12, decimal_places=2)
    orders_today = serializers.IntegerField()
    orders_this_week = serializers.IntegerField()
    orders_this_month = serializers.IntegerField()
