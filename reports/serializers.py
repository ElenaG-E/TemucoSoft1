from rest_framework import serializers
from django.db import models
from .models import Report, ReportTemplate


class ReportSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Report"""
    report_type_display = serializers.CharField(source='get_report_type_display', read_only=True)
    generated_by_name = serializers.CharField(source='generated_by.username', read_only=True)
    company_name = serializers.CharField(source='company.name', read_only=True)
    is_recent = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Report
        fields = [
            'id', 'report_type', 'report_type_display', 'title',
            'parameters', 'data', 'generated_by', 'generated_by_name',
            'company', 'company_name', 'created_at', 'is_recent'
        ]
        read_only_fields = ['id', 'created_at', 'is_recent']


class ReportCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear reportes"""
    
    class Meta:
        model = Report
        fields = ['report_type', 'title', 'parameters', 'company']
    
    def validate_report_type(self, value):
        # Solo ciertos tipos de reporte son válidos
        valid_types = ['stock', 'sales', 'profit', 'suppliers', 'inventory_movement', 'customer_analysis']
        if value not in valid_types:
            raise serializers.ValidationError('Tipo de reporte no válido')
        return value
    
    def create(self, validated_data):
        user = self.context.get('user')
        validated_data['generated_by'] = user
        return super().create(validated_data)


class ReportUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualizar reportes"""
    
    class Meta:
        model = Report
        fields = ['title', 'parameters']
    
    def validate_parameters(self, value):
        # Validar estructura de parámetros
        if not isinstance(value, dict):
            raise serializers.ValidationError('Los parámetros deben ser un diccionario')
        return value


class ReportListSerializer(serializers.ModelSerializer):
    """Serializer para listar reportes"""
    report_type_display = serializers.CharField(source='get_report_type_display', read_only=True)
    generated_by_name = serializers.CharField(source='generated_by.username', read_only=True)
    is_recent = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Report
        fields = [
            'id', 'report_type', 'report_type_display', 'title',
            'generated_by_name', 'created_at', 'is_recent'
        ]


class ReportTemplateSerializer(serializers.ModelSerializer):
    """Serializer para el modelo ReportTemplate"""
    report_type_display = serializers.CharField(source='get_report_type_display', read_only=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = ReportTemplate
        fields = [
            'id', 'name', 'report_type', 'report_type_display',
            'description', 'default_parameters', 'is_active',
            'created_by', 'created_by_name', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'created_by_name']


class ReportTemplateCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear plantillas de reporte"""
    
    class Meta:
        model = ReportTemplate
        fields = ['name', 'report_type', 'description', 'default_parameters']
    
    def validate_report_type(self, value):
        valid_types = ['stock', 'sales', 'profit', 'suppliers', 'inventory_movement', 'customer_analysis']
        if value not in valid_types:
            raise serializers.ValidationError('Tipo de reporte no válido')
        return value
    
    def validate_default_parameters(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError('Los parámetros por defecto deben ser un diccionario')
        return value
    
    def create(self, validated_data):
        user = self.context.get('user')
        validated_data['created_by'] = user
        return super().create(validated_data)


class ReportTemplateUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualizar plantillas de reporte"""
    
    class Meta:
        model = ReportTemplate
        fields = ['name', 'description', 'default_parameters', 'is_active']
    
    def validate_default_parameters(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError('Los parámetros por defecto deben ser un diccionario')
        return value


class ReportTemplateListSerializer(serializers.ModelSerializer):
    """Serializer para listar plantillas de reporte"""
    report_type_display = serializers.CharField(source='get_report_type_display', read_only=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = ReportTemplate
        fields = [
            'id', 'name', 'report_type', 'report_type_display',
            'description', 'is_active', 'created_by_name', 'created_at'
        ]


class StockReportSerializer(serializers.Serializer):
    """Serializer para reporte de stock"""
    product_id = serializers.IntegerField()
    sku = serializers.CharField()
    name = serializers.CharField()
    category = serializers.CharField()
    current_stock = serializers.IntegerField()
    total_value = serializers.DecimalField(max_digits=15, decimal_places=2)
    low_stock = serializers.BooleanField()
    last_movement = serializers.DateTimeField()


class SalesReportSerializer(serializers.Serializer):
    """Serializer para reporte de ventas"""
    date = serializers.DateField()
    total_sales = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_profit = serializers.DecimalField(max_digits=15, decimal_places=2)
    average_ticket = serializers.DecimalField(max_digits=12, decimal_places=2)
    top_product = serializers.CharField()


class ProfitReportSerializer(serializers.Serializer):
    """Serializer para reporte de ganancias"""
    period = serializers.CharField()
    total_revenue = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_cost = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_profit = serializers.DecimalField(max_digits=15, decimal_places=2)
    profit_margin = serializers.DecimalField(max_digits=5, decimal_places=2)


class SupplierReportSerializer(serializers.Serializer):
    """Serializer para reporte de proveedores"""
    supplier_id = serializers.IntegerField()
    name = serializers.CharField()
    total_purchases = serializers.IntegerField()
    total_spent = serializers.DecimalField(max_digits=15, decimal_places=2)
    last_purchase = serializers.DateField()


class InventoryMovementReportSerializer(serializers.Serializer):
    """Serializer para reporte de movimientos de inventario"""
    date = serializers.DateField()
    movement_type = serializers.CharField()
    product_name = serializers.CharField()
    quantity = serializers.IntegerField()
    reference = serializers.CharField()
    notes = serializers.CharField()


class CustomerAnalysisSerializer(serializers.Serializer):
    """Serializer para análisis de clientes"""
    customer_type = serializers.CharField()
    total_orders = serializers.IntegerField()
    average_order_value = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_revenue = serializers.DecimalField(max_digits=15, decimal_places=2)
