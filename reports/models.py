from django.db import models
from django.utils import timezone


class Report(models.Model):
    REPORT_TYPES = [
        ('stock', 'Reporte de Stock'),
        ('sales', 'Reporte de Ventas'),
        ('profit', 'Reporte de Ganancias'),
        ('suppliers', 'Reporte de Proveedores'),
        ('inventory_movement', 'Movimientos de Inventario'),
        ('customer_analysis', 'Análisis de Clientes'),
    ]
    
    report_type = models.CharField(max_length=30, choices=REPORT_TYPES)
    title = models.CharField(max_length=255)
    parameters = models.JSONField(default=dict, blank=True)  # Parámetros del reporte (fechas, filtros, etc.)
    data = models.JSONField(default=dict, blank=True)  # Datos del reporte generado
    generated_by = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='reports')
    company = models.ForeignKey('companies.Company', on_delete=models.CASCADE, related_name='reports')
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'reports'
        verbose_name = 'Reporte'
        verbose_name_plural = 'Reportes'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.get_report_type_display()}"
    
    @property
    def is_recent(self):
        # Un reporte es reciente si se generó en las últimas 24 horas
        return (timezone.now() - self.created_at).days < 1


class ReportTemplate(models.Model):
    REPORT_TYPES = [
        ('stock', 'Reporte de Stock'),
        ('sales', 'Reporte de Ventas'),
        ('profit', 'Reporte de Ganancias'),
        ('suppliers', 'Reporte de Proveedores'),
        ('inventory_movement', 'Movimientos de Inventario'),
        ('customer_analysis', 'Análisis de Clientes'),
    ]
    
    name = models.CharField(max_length=255)
    report_type = models.CharField(max_length=30, choices=REPORT_TYPES)
    description = models.TextField(blank=True)
    default_parameters = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='report_templates')
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'report_templates'
        verbose_name = 'Plantilla de Reporte'
        verbose_name_plural = 'Plantillas de Reportes'
        ordering = ['name']
    
    def __str__(self):
        return self.name
