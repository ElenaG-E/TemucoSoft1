
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone


class Branch(models.Model):
    name = models.CharField(max_length=255)
    address = models.TextField()
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    company = models.ForeignKey('companies.Company', on_delete=models.CASCADE, related_name='branches')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'branches'
        verbose_name = 'Sucursal'
        verbose_name_plural = 'Sucursales'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.company.name} - {self.name}"


class Inventory(models.Model):
    MOVEMENT_TYPES = [
        ('entrada', 'Entrada'),
        ('salida', 'Salida'),
        ('ajuste', 'Ajuste'),
        ('devolucion', 'Devolución'),
        ('perdida', 'Pérdida'),
    ]
    
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name='inventory')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='inventory')
    stock = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    reorder_point = models.IntegerField(default=10, validators=[MinValueValidator(0)])
    last_updated = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'inventory'
        verbose_name = 'Inventario'
        verbose_name_plural = 'Inventarios'
        unique_together = ['branch', 'product']
        ordering = ['branch', 'product__name']
    
    def __str__(self):
        return f"{self.branch.name} - {self.product.name}: {self.stock}"
    
    @property
    def needs_reorder(self):
        return self.stock <= self.reorder_point
    
    @property
    def stock_status(self):
        if self.stock == 0:
            return 'sin_stock'
        elif self.stock <= self.reorder_point:
            return 'stock_bajo'
        else:
            return 'stock_ok'


class InventoryMovement(models.Model):
    MOVEMENT_TYPES = [
        ('entrada', 'Entrada'),
        ('salida', 'Salida'),
        ('ajuste', 'Ajuste'),
        ('devolucion', 'Devolución'),
        ('perdida', 'Pérdida'),
    ]
    
    inventory = models.ForeignKey(Inventory, on_delete=models.CASCADE, related_name='movements')
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_TYPES)
    quantity = models.IntegerField()
    reference_type = models.CharField(max_length=50, blank=True)  # sale, purchase, adjustment, etc.
    reference_id = models.CharField(max_length=50, blank=True)    # ID del objeto relacionado
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    
    class Meta:
        db_table = 'inventory_movements'
        verbose_name = 'Movimiento de Inventario'
        verbose_name_plural = 'Movimientos de Inventario'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.inventory} - {self.get_movement_type_display()}: {self.quantity}"
    
    @property
    def is_positive_movement(self):
        return self.movement_type in ['entrada', 'devolucion', 'ajuste'] and self.quantity > 0
