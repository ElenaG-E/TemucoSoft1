
from rest_framework import serializers
from django.db import models
from .models import Supplier, Purchase, PurchaseItem


class SupplierSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Supplier"""
    company_name = serializers.CharField(source='company.name', read_only=True)
    total_purchases = serializers.SerializerMethodField()
    total_spent = serializers.SerializerMethodField()
    
    class Meta:
        model = Supplier
        fields = [
            'id', 'name', 'rut', 'contact_person', 'email', 
            'phone', 'address', 'company', 'company_name', 
            'is_active', 'created_at', 'total_purchases', 'total_spent'
        ]
        read_only_fields = ['id', 'created_at']
    
    def get_total_purchases(self, obj):
        return obj.purchases.count()
    
    def get_total_spent(self, obj):
        total = obj.purchases.aggregate(
            total=models.Sum('total_amount')
        )['total'] or 0
        return total


class SupplierCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear proveedores"""
    
    class Meta:
        model = Supplier
        fields = ['name', 'rut', 'contact_person', 'email', 'phone', 'address']
    
    def validate_rut(self, value):
        from accounts.validators import validate_rut_chile
        try:
            validate_rut_chile(value)
        except Exception as e:
            raise serializers.ValidationError(str(e))
        
        # Verificar que el RUT no exista en la misma empresa
        company = self.context.get('company')
        if company and Supplier.objects.filter(rut=value, company=company).exists():
            raise serializers.ValidationError('Ya existe un proveedor con este RUT en tu empresa')
        
        return value


class SupplierUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualizar proveedores"""
    
    class Meta:
        model = Supplier
        fields = ['name', 'contact_person', 'email', 'phone', 'address', 'is_active']
    
    def validate_rut(self, value):
        # RUT no se puede modificar una vez creado
        if self.instance and value != self.instance.rut:
            raise serializers.ValidationError('No se puede modificar el RUT de un proveedor existente')
        return value


class PurchaseItemSerializer(serializers.ModelSerializer):
    """Serializer para items de compra"""
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    
    class Meta:
        model = PurchaseItem
        fields = ['id', 'product', 'product_name', 'product_sku', 'quantity', 'unit_cost', 'total_cost']
        read_only_fields = ['id', 'total_cost']


class PurchaseItemCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear items de compra"""
    
    class Meta:
        model = PurchaseItem
        fields = ['product', 'quantity', 'unit_cost']
    
    def validate_quantity(self, value):
        from accounts.validators import validate_positive_integer
        validate_positive_integer(value)
        return value
    
    def validate_unit_cost(self, value):
        from accounts.validators import validate_price_range
        validate_price_range(value)
        return value


class PurchaseSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Purchase"""
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    items = PurchaseItemSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Purchase
        fields = [
            'id', 'supplier', 'supplier_name', 'purchase_number', 'total_amount',
            'status', 'status_display', 'purchase_date', 'expected_delivery',
            'notes', 'created_at', 'created_by', 'created_by_name', 'items'
        ]
        read_only_fields = ['id', 'created_at', 'purchase_number', 'total_amount']


class PurchaseCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear compras"""
    items = PurchaseItemCreateSerializer(many=True)
    
    class Meta:
        model = Purchase
        fields = ['supplier', 'expected_delivery', 'notes', 'items']
    
    def create(self, validated_data):
        items_data = validated_data.pop('items')
        user = self.context.get('user')
        
        # Generar número de compra único
        from django.utils import timezone
        last_purchase = Purchase.objects.filter(
            created_at__date=timezone.now().date()
        ).order_by('id').last()
        
        if last_purchase:
            last_number = int(last_purchase.purchase_number.split('-')[-1])
            new_number = last_number + 1
        else:
            new_number = 1
        
        purchase_number = f"COMP-{timezone.now().strftime('%Y%m%d')}-{new_number:04d}"
        
        purchase = Purchase.objects.create(
            purchase_number=purchase_number,
            created_by=user,
            **validated_data
        )
        
        # Crear items de compra
        total_amount = 0
        for item_data in items_data:
            purchase_item = PurchaseItem.objects.create(
                purchase=purchase,
                **item_data
            )
            total_amount += purchase_item.total_cost
        
        purchase.total_amount = total_amount
        purchase.save()
        
        return purchase


class PurchaseUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualizar compras"""
    
    class Meta:
        model = Purchase
        fields = ['status', 'expected_delivery', 'notes']
    
    def validate_status(self, value):
        # Solo gerente y admin_cliente pueden cambiar status
        user = self.context.get('user')
        if user and user.role not in ['gerente', 'admin_cliente']:
            raise serializers.ValidationError('No tienes permisos para cambiar el estado de una compra')
        return value


class PurchaseListSerializer(serializers.ModelSerializer):
    """Serializer para listar compras"""
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    items_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Purchase
        fields = [
            'id', 'purchase_number', 'supplier_name', 'total_amount',
            'status', 'status_display', 'purchase_date', 'expected_delivery',
            'created_at', 'created_by_name', 'items_count'
        ]
    
    def get_items_count(self, obj):
        return obj.items.count()


class SupplierStatsSerializer(serializers.Serializer):
    """Serializer para estadísticas de proveedores"""
    total_suppliers = serializers.IntegerField()
    active_suppliers = serializers.IntegerField()
    total_purchases = serializers.IntegerField()
    total_spent = serializers.DecimalField(max_digits=15, decimal_places=2)
    pending_purchases = serializers.IntegerField()
    top_suppliers = serializers.ListField(
        child=serializers.DictField()
    )
