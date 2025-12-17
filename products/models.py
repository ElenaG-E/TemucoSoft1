
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone


class Product(models.Model):
    CATEGORY_CHOICES = [
        ('alimentos', 'Alimentos'),
        ('bebidas', 'Bebidas'),
        ('limpieza', 'Limpieza'),
        ('higiene', 'Higiene'),
        ('farmacia', 'Farmacia'),
        ('ropa', 'Ropa'),
        ('electronica', 'Electrónica'),
        ('hogar', 'Hogar'),
        ('deportes', 'Deportes'),
        ('libros', 'Libros'),
        ('otros', 'Otros'),
    ]
    
    sku = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    cost = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    company = models.ForeignKey('companies.Company', on_delete=models.CASCADE, related_name='products')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'products'
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.sku} - {self.name}"
    
    @property
    def profit_margin(self):
        if self.cost > 0:
            return ((self.price - self.cost) / self.cost) * 100
        return 0
