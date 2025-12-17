
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone


class Sale(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ('efectivo', 'Efectivo'),
        ('tarjeta_debito', 'Tarjeta Débito'),
        ('tarjeta_credito', 'Tarjeta Crédito'),
        ('transferencia', 'Transferencia'),
        ('mixto', 'Pago Mixto'),
    ]
    
    branch = models.ForeignKey('inventory.Branch', on_delete=models.CASCADE, related_name='sales')
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='sales')
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    cash_received = models.DecimalField(max_digits=12, decimal_places=2, default=0, blank=True, null=True)
    change = models.DecimalField(max_digits=12, decimal_places=2, default=0, blank=True, null=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'sales'
        verbose_name = 'Venta'
        verbose_name_plural = 'Ventas'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Venta #{self.id} - {self.branch.name} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"
    
    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())
    
    @property
    def total_profit(self):
        return sum(item.total_profit for item in self.items.all())
    
    def calculate_total(self):
        self.total = sum(item.total_price for item in self.items.all())
        if self.payment_method == 'efectivo' and self.cash_received:
            self.change = self.cash_received - self.total
        return self.total
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Recalcular total después de guardar items
        self.calculate_total()
        super().save(update_fields=['total', 'change'])


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    
    class Meta:
        db_table = 'sale_items'
        verbose_name = 'Item de Venta'
        verbose_name_plural = 'Items de Venta'
    
    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
    
    @property
    def unit_cost(self):
        return self.product.cost
    
    @property
    def total_cost(self):
        return self.unit_cost * self.quantity
    
    @property
    def total_profit(self):
        return self.total_price - self.total_cost
    
    @property
    def profit_margin(self):
        if self.total_cost > 0:
            return (self.total_profit / self.total_cost) * 100
        return 0
    
    def save(self, *args, **kwargs):
        self.total_price = self.quantity * self.unit_price
        super().save(*args, **kwargs)
        # Actualizar el total de la venta
        self.sale.calculate_total()
        self.sale.save(update_fields=['total', 'change'])
