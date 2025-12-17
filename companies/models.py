from django.db import models
from django.utils import timezone


class Company(models.Model):
    PLAN_CHOICES = [
        ('basico', 'Básico'),
        ('estandar', 'Estándar'),
        ('premium', 'Premium'),
    ]
    
    name = models.CharField(max_length=255)
    rut = models.CharField(max_length=12, unique=True)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField()
    plan = models.CharField(max_length=20, choices=PLAN_CHOICES, default='basico')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'companies'
        verbose_name = 'Empresa'
        verbose_name_plural = 'Empresas'
    
    def __str__(self):
        return self.name
