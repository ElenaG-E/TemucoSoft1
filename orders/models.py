from django.db import models
from django.core.validators import MinValueValidator, EmailValidator
from django.utils import timezone


class Order(models.Model):
    STATUS_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('confirmado', 'Confirmado'),
        ('preparando', 'Preparando'),
        ('enviado', 'Enviado'),
        ('entregado', 'Entregado'),
        ('cancelado', 'Cancelado'),
    ]
    
    order_number = models.CharField(max_length=50, unique=True)
    customer_name = models.CharField(max_length=255)
    customer_email = models.EmailField(validators=[EmailValidator()])
    customer_phone = models.CharField(max_length=20, blank=True)
    customer_address = models.TextField()
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pendiente')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'orders'
        verbose_name = 'Pedido'
        verbose_name_plural = 'Pedidos'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Pedido #{self.order_number} - {self.customer_name}"
    
    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())
    
    def calculate_total(self):
        self.total = sum(item.total_price for item in self.items.all())
        return self.total
    
    def save(self, *args, **kwargs):
        if not self.order_number:
            # Generar número de orden único
            last_order = Order.objects.filter(created_at__date=timezone.now().date()).order_by('id').last()
            if last_order:
                last_number = int(last_order.order_number.split('-')[-1])
                new_number = last_number + 1
            else:
                new_number = 1
            self.order_number = f"ORD-{timezone.now().strftime('%Y%m%d')}-{new_number:04d}"
        
        super().save(*args, **kwargs)
        # Recalcular total después de guardar items
        self.calculate_total()
        super().save(update_fields=['total', 'updated_at'])


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    
    class Meta:
        db_table = 'order_items'
        verbose_name = 'Item de Pedido'
        verbose_name_plural = 'Items de Pedido'
    
    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
    
    def save(self, *args, **kwargs):
        self.total_price = self.quantity * self.unit_price
        super().save(*args, **kwargs)
        # Actualizar el total del pedido
        self.order.calculate_total()
        self.order.save(update_fields=['total', 'updated_at'])
