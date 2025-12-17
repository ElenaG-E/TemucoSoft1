from rest_framework import serializers
from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Product"""
    profit_margin = serializers.ReadOnlyField()
    company_name = serializers.CharField(source='company.name', read_only=True)
    current_stock = serializers.SerializerMethodField()
    
    class Meta:
        model = Product
        fields = [
            'id', 'sku', 'name', 'description', 'price', 'cost', 
            'category', 'company', 'company_name', 'is_active', 
            'created_at', 'updated_at', 'profit_margin', 'current_stock'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_current_stock(self, obj):
        """Obtiene el stock total del producto en todas las sucursales"""
        from inventory.models import Inventory
        total_stock = Inventory.objects.filter(product=obj).aggregate(
            total=models.Sum('stock')
        )['total'] or 0
        return total_stock


class ProductListSerializer(serializers.ModelSerializer):
    """Serializer para listar productos"""
    profit_margin = serializers.ReadOnlyField()
    current_stock = serializers.SerializerMethodField()
    low_stock = serializers.SerializerMethodField()
    
    class Meta:
        model = Product
        fields = [
            'id', 'sku', 'name', 'price', 'category', 
            'is_active', 'profit_margin', 'current_stock', 'low_stock'
        ]
    
    def get_current_stock(self, obj):
        from inventory.models import Inventory
        total_stock = Inventory.objects.filter(product=obj).aggregate(
            total=models.Sum('stock')
        )['total'] or 0
        return total_stock
    
    def get_low_stock(self, obj):
        from inventory.models import Inventory
        low_stock_items = Inventory.objects.filter(
            product=obj, 
            stock__lte=models.F('reorder_point')
        ).count()
        return low_stock_items > 0


class ProductCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear productos"""
    
    class Meta:
        model = Product
        fields = ['sku', 'name', 'description', 'price', 'cost', 'category']
    
    def validate_sku(self, value):
        from accounts.validators import validate_sku_format
        validate_sku_format(value)
        
        # Verificar que el SKU no exista en la misma empresa
        company = self.context.get('company')
        if company and Product.objects.filter(sku=value, company=company).exists():
            raise serializers.ValidationError('Ya existe un producto con este SKU en tu empresa')
        
        return value
    
    def validate_price(self, value):
        from accounts.validators import validate_price_range
        validate_price_range(value)
        return value
    
    def validate_cost(self, value):
        from accounts.validators import validate_price_range
        validate_price_range(value)
        return value


class ProductUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualizar productos"""
    
    class Meta:
        model = Product
        fields = ['name', 'description', 'price', 'cost', 'category', 'is_active']
    
    def validate_price(self, value):
        from accounts.validators import validate_price_range
        validate_price_range(value)
        return value
    
    def validate_cost(self, value):
        from accounts.validators import validate_price_range
        validate_price_range(value)
        return value


class ProductStockSerializer(serializers.Serializer):
    """Serializer para manejo de stock de productos"""
    product_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=0)
    movement_type = serializers.ChoiceField(choices=[
        ('entrada', 'Entrada'),
        ('salida', 'Salida'),
        ('ajuste', 'Ajuste'),
        ('devolucion', 'Devolución'),
        ('perdida', 'Pérdida'),
    ])
    notes = serializers.CharField(required=False, allow_blank=True)
    
    def validate_product_id(self, value):
        from products.models import Product
        company = self.context.get('company')
        if not Product.objects.filter(id=value, company=company).exists():
            raise serializers.ValidationError('Producto no encontrado')
        return value


class ProductCategorySerializer(serializers.Serializer):
    """Serializer para categorías de productos"""
    category = serializers.CharField()
    count = serializers.IntegerField()
    total_value = serializers.DecimalField(max_digits=15, decimal_places=2)


class ProductLowStockSerializer(serializers.Serializer):
    """Serializer para productos con stock bajo"""
    product_id = serializers.IntegerField()
    sku = serializers.CharField()
    name = serializers.CharField()
    current_stock = serializers.IntegerField()
    reorder_point = serializers.IntegerField()
    category = serializers.CharField()
    branch_name = serializers.CharField()
    branch_id = serializers.IntegerField()
