from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from datetime import date


class Subscription(models.Model):
    PLAN_CHOICES = [
        ('basico', 'Básico'),
        ('estandar', 'Estándar'),
        ('premium', 'Premium'),
    ]
    
    company = models.ForeignKey('companies.Company', on_delete=models.CASCADE, related_name='subscriptions')
    plan_name = models.CharField(max_length=20, choices=PLAN_CHOICES)
    start_date = models.DateField()
    end_date = models.DateField()
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'subscriptions'
        verbose_name = 'Suscripción'
        verbose_name_plural = 'Suscripciones'
        ordering = ['-start_date']
    
    def __str__(self):
        return f"{self.company.name} - {self.get_plan_name_display()}"
    
    @property
    def is_expired(self):
        return date.today() > self.end_date
    
    @property
    def days_remaining(self):
        if self.is_expired:
            return 0
        return (self.end_date - date.today()).days
    
    @property
    def is_expiring_soon(self):
        return self.days_remaining <= 30 and self.days_remaining > 0
    
    def save(self, *args, **kwargs):
        # Validar que end_date sea mayor que start_date
        if self.end_date <= self.start_date:
            raise ValueError("La fecha de fin debe ser posterior a la fecha de inicio")
        super().save(*args, **kwargs)


class PlanFeature(models.Model):
    PLAN_CHOICES = [
        ('basico', 'Básico'),
        ('estandar', 'Estándar'),
        ('premium', 'Premium'),
    ]
    
    FEATURE_TYPES = [
        ('max_branches', 'Máximo de Sucursales'),
        ('max_products', 'Máximo de Productos'),
        ('max_users', 'Máximo de Usuarios'),
        ('api_access', 'Acceso a API'),
        ('reports', 'Reportes Avanzados'),
        ('support', 'Soporte Técnico'),
        ('pos_devices', 'Dispositivos POS'),
        ('ecommerce', 'Tienda Online'),
        ('integrations', 'Integraciones'),
    ]
    
    plan = models.CharField(max_length=20, choices=PLAN_CHOICES)
    feature_type = models.CharField(max_length=30, choices=FEATURE_TYPES)
    feature_value = models.CharField(max_length=100)  # Puede ser número o texto
    description = models.TextField(blank=True)
    
    class Meta:
        db_table = 'plan_features'
        verbose_name = 'Característica del Plan'
        verbose_name_plural = 'Características de los Planes'
        unique_together = ['plan', 'feature_type']
    
    def __str__(self):
        return f"{self.get_plan_display()} - {self.get_feature_type_display()}"
