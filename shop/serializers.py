from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.db import models
from .models import Cart, CartItem, Payment


class CartItemSerializer(serializers.ModelSerializer):
    """Serializer para items del carrito"""
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    product_price = serializers.DecimalField(source='product.price', max_digits=10, decimal_places=2, read_only=True)
    unit_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    
    class Meta:
        model = CartItem
        fields = [
            'id', 'product', 'product_name', 'product_sku', 
            'product_price', 'quantity', 'unit_price', 'total_price'
        ]
        read_only_fields = ['id', 'unit_price', 'total_price']



class CartItemCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear items del carrito"""
    
    class Meta:
        model = CartItem
        fields = ['product', 'quantity']
    
    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError('La cantidad debe ser mayor a cero')
        return value


class CartSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Cart"""
    items = CartItemSerializer(many=True, read_only=True)
    total_items = serializers.IntegerField(read_only=True)
    total_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    
    class Meta:
        model = Cart
        fields = [
            'id', 'created_at', 'updated_at', 'total_items', 'total_price', 'items'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'total_items', 'total_price']


class CartCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear carrito"""
    items = CartItemCreateSerializer(many=True, required=False)
    
    class Meta:
        model = Cart
        fields = ['session_key', 'items']
    
    def create(self, validated_data):
        items_data = validated_data.pop('items', [])
        user = self.context.get('user')
        session_key = validated_data.get('session_key')
        
        # Si hay usuario autenticado, usar su carrito o crear uno nuevo
        if user:
            cart, created = Cart.objects.get_or_create(user=user)
        else:
            # Para usuarios no autenticados, usar session_key
            cart, created = Cart.objects.get_or_create(session_key=session_key)
        
        # Agregar items al carrito
        for item_data in items_data:
            cart_item, created = CartItem.objects.get_or_create(
                cart=cart,
                product=item_data['product'],
                defaults={'quantity': item_data['quantity']}
            )
            
            if not created:
                # Si el item ya existe, actualizar cantidad
                cart_item.quantity += item_data['quantity']
                cart_item.save()
        
        return cart


class PaymentSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Payment"""
    payment_method_display = serializers.CharField(source='get_payment_method_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Payment
        fields = [
            'id', 'order', 'payment_method', 'payment_method_display',
            'amount', 'status', 'status_display', 'transaction_id',
            'payment_date', 'notes', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'payment_date']


class PaymentCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear pagos"""
    
    class Meta:
        model = Payment
        fields = ['order', 'payment_method', 'amount', 'notes']
    
    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError('El monto debe ser mayor a cero')
        return value


class PaymentUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualizar pagos"""
    
    class Meta:
        model = Payment
        fields = ['status', 'transaction_id', 'notes']
    
    def validate_status(self, value):
        # Solo se pueden cambiar ciertos estados
        allowed_statuses = ['completado', 'fallido', 'cancelado']
        if value not in allowed_statuses:
            raise serializers.ValidationError('Estado de pago no válido')
        return value


class CartStatsSerializer(serializers.Serializer):
    """Serializer para estadísticas del carrito"""
    total_carts = serializers.IntegerField()
    total_items = serializers.IntegerField()
    total_value = serializers.DecimalField(max_digits=15, decimal_places=2)
    abandoned_carts = serializers.IntegerField()
    conversion_rate = serializers.FloatField()
    average_cart_value = serializers.DecimalField(max_digits=12, decimal_places=2)


class PaymentStatsSerializer(serializers.Serializer):
    """Serializer para estadísticas de pagos"""
    total_payments = serializers.IntegerField()
    completed_payments = serializers.IntegerField()
    pending_payments = serializers.IntegerField()
    failed_payments = serializers.IntegerField()
    total_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    payments_today = serializers.IntegerField()
    payments_this_week = serializers.IntegerField()
    payments_this_month = serializers.IntegerField()
    average_payment = serializers.DecimalField(max_digits=12, decimal_places=2)
    payment_methods = serializers.ListField(
        child=serializers.DictField()
    )
