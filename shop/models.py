from django.db import models
from django.core.validators import MinValueValidator
from django.contrib.auth import get_user_model


class Cart(models.Model):
    user = models.OneToOneField(get_user_model(), on_delete=models.CASCADE, null=True, blank=True, related_name='cart')
    session_key = models.CharField(max_length=40, null=True, blank=True)  # Para usuarios no autenticados
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'carts'
        verbose_name = 'Carrito'
        verbose_name_plural = 'Carritos'
    
    def __str__(self):
        if self.user:
            return f"Carrito de {self.user.username}"
        return f"Carrito de sesión {self.session_key}"
    
    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())
    
    @property
    def total_price(self):
        return sum(item.total_price for item in self.items.all())
    
    def clear(self):
        self.items.all().delete()


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    created_at = models.DateTimeField(default=models.DateTimeField(auto_now_add=True))
    
    class Meta:
        db_table = 'cart_items'
        verbose_name = 'Item del Carrito'
        verbose_name_plural = 'Items del Carrito'
        unique_together = ['cart', 'product']
    
    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
    
    @property
    def unit_price(self):
        return self.product.price
    
    @property
    def total_price(self):
        return self.quantity * self.unit_price
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Actualizar el timestamp del carrito
        self.cart.updated_at = models.DateTimeField(auto_now=True)
        self.cart.save(update_fields=['updated_at'])
    
    def delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
        # Actualizar el timestamp del carrito
        self.cart.updated_at = models.DateTimeField(auto_now=True)
        self.cart.save(update_fields=['updated_at'])


class Payment(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ('efectivo', 'Efectivo'),
        ('tarjeta_debito', 'Tarjeta Débito'),
        ('tarjeta_credito', 'Tarjeta Crédito'),
        ('transferencia', 'Transferencia'),
        ('paypal', 'PayPal'),
        ('mercadopago', 'MercadoPago'),
    ]
    
    STATUS_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('procesando', 'Procesando'),
        ('completado', 'Completado'),
        ('fallido', 'Fallido'),
        ('cancelado', 'Cancelado'),
    ]
    
    order = models.OneToOneField('orders.Order', on_delete=models.CASCADE, related_name='payment')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pendiente')
    transaction_id = models.CharField(max_length=100, blank=True)  # ID de la transacción del procesador
    payment_date = models.DateTimeField(blank=True, null=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=models.DateTimeField(auto_now_add=True))
    
    class Meta:
        db_table = 'payments'
        verbose_name = 'Pago'
        verbose_name_plural = 'Pagos'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Pago {self.get_payment_method_display()} - ${self.amount}"
    
    def mark_as_completed(self, transaction_id=None):
        self.status = 'completado'
        self.payment_date = models.DateTimeField.auto_now()
        if transaction_id:
            self.transaction_id = transaction_id
        self.save()
    
    def mark_as_failed(self):
        self.status = 'fallido'
        self.save()

