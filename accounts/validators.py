import re
from django.core.exceptions import ValidationError
from django.utils import timezone


def validate_rut_chile(rut):
    """
    Valida un RUT chileno.
    Acepta formatos: 12345678-9, 12.345.678-9, 123456789
    """
    if not rut:
        return
    
    # Limpiar el RUT: remover puntos, guiones y espacios
    rut_limpio = re.sub(r'[.\-\s]', '', str(rut).upper())
    
    # Verificar formato básico: 7-8 dígitos + guión + dígito verificador
    if not re.match(r'^\d{7,8}[K0-9]$', rut_limpio):
        raise ValidationError('RUT debe tener formato: 12.345.678-9 o 12345678-9')
    
    # Separar cuerpo y dígito verificador
    cuerpo = rut_limpio[:-1]
    dv = rut_limpio[-1]
    
    # Calcular dígito verificador
    suma = 0
    multiplicador = 2
    
    # Procesar de derecha a izquierda
    for digito in reversed(cuerpo):
        suma += int(digito) * multiplicador
        multiplicador += 1
        if multiplicador > 7:
            multiplicador = 2
    
    # Calcular dígito verificador
    resto = suma % 11
    dv_calculado = 11 - resto
    
    if dv_calculado == 11:
        dv_calculado = '0'
    elif dv_calculado == 10:
        dv_calculado = 'K'
    else:
        dv_calculado = str(dv_calculado)
    
    if dv != dv_calculado:
        raise ValidationError('RUT inválido: dígito verificador incorrecto')


def validate_future_date(value):
    """Valida que la fecha no sea futura"""
    if value and value > timezone.now().date():
        raise ValidationError('La fecha no puede ser futura')


def validate_past_date(value):
    """Valida que la fecha no sea pasada"""
    if value and value < timezone.now().date():
        raise ValidationError('La fecha no puede ser pasada')


def validate_positive_decimal(value):
    """Valida que un decimal sea positivo"""
    if value < 0:
        raise ValidationError('El valor debe ser positivo')


def validate_positive_integer(value):
    """Valida que un entero sea positivo"""
    if value < 0:
        raise ValidationError('El valor debe ser positivo')


def validate_email_domain(email):
    """Valida que el email tenga un dominio válido"""
    if email and '@' in email:
        dominio = email.split('@')[1]
        if not re.match(r'^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', dominio):
            raise ValidationError('El dominio del email no es válido')


def validate_phone_chile(phone):
    """Valida formato de teléfono chileno"""
    if phone:
        # Remover espacios y guiones
        phone_limpio = re.sub(r'[.\-\s]', '', phone)
        
        # Aceptar formatos: +56912345678, 56912345678, 912345678
        if not re.match(r'^(\+?569\d{8}|9\d{8})$', phone_limpio):
            raise ValidationError('Teléfono debe tener formato: +56912345678 o 912345678')


def validate_sku_format(sku):
    """Valida formato de SKU"""
    if sku:
        # SKU debe ser alfanumérico, puede contener guiones y guiones bajos
        if not re.match(r'^[A-Z0-9\-_]+$', sku.upper()):
            raise ValidationError('SKU debe contener solo letras, números, guiones y guiones bajos')


def validate_subscription_dates(start_date, end_date):
    """Valida fechas de suscripción"""
    if start_date and end_date:
        if start_date >= end_date:
            raise ValidationError('La fecha de fin debe ser posterior a la fecha de inicio')
        
        # La suscripción no puede empezar en el pasado si es una nueva suscripción
        if start_date < timezone.now().date() and start_date != timezone.now().date():
            raise ValidationError('La suscripción no puede empezar en el pasado')


def validate_stock_quantity(quantity, allow_negative=False):
    """Valida cantidad de stock"""
    if not allow_negative and quantity < 0:
        raise ValidationError('El stock no puede ser negativo')
    
    if quantity > 999999:
        raise ValidationError('La cantidad excede el límite máximo')


def validate_price_range(price):
    """Valida rango de precio"""
    if price < 0:
        raise ValidationError('El precio no puede ser negativo')
    
    if price > 999999999.99:
        raise ValidationError('El precio excede el límite máximo')


def validate_role_change(user, new_role):
    """Valida cambios de rol de usuario"""
    # Solo super_admin puede cambiar roles
    if not user.is_superuser and user.role != 'super_admin':
        raise ValidationError('No tienes permisos para cambiar roles de usuario')
    
    # Un usuario no puede degradar su propio rol
    if user.id == getattr(user, 'user_id', None) and user.role != new_role:
        raise ValidationError('No puedes cambiar tu propio rol')


def validate_company_plan_change(company, new_plan):
    """Valida cambios de plan de empresa"""
    # Solo super_admin puede cambiar planes
    if hasattr(company, '_current_user') and company._current_user.role != 'super_admin':
        raise ValidationError('No tienes permisos para cambiar el plan de la empresa')
    
    # Planes válidos
    planes_validos = ['basico', 'estandar', 'premium']
    if new_plan not in planes_validos:
        raise ValidationError('Plan no válido')


def validate_purchase_against_inventory(purchase_items, branch):
    """Valida que los items de compra sean válidos para la sucursal"""
    from products.models import Product
    from inventory.models import Inventory
    
    for item in purchase_items:
        # Verificar que el producto existe y está activo
        if not Product.objects.filter(id=item.product_id, is_active=True).exists():
            raise ValidationError(f'Producto {item.product.name} no válido o inactivo')
        
        # Verificar que existe inventario para la sucursal
        if not Inventory.objects.filter(branch=branch, product=item.product).exists():
            raise ValidationError(f'No existe inventario para {item.product.name} en {branch.name}')


def validate_sale_against_inventory(sale_items, branch):
    """Valida que los items de venta tengan stock suficiente"""
    from inventory.models import Inventory
    
    for item in sale_items:
        try:
            inventory = Inventory.objects.get(branch=branch, product=item.product)
            if inventory.stock < item.quantity:
                raise ValidationError(
                    f'Stock insuficiente para {item.product.name}. '
                    f'Disponible: {inventory.stock}, Solicitado: {item.quantity}'
                )
        except Inventory.DoesNotExist:
            raise ValidationError(f'No existe inventario para {item.product.name} en {branch.name}')


def validate_user_company_access(user, company):
    """Valida que el usuario tenga acceso a la empresa"""
    # Super_admin tiene acceso a todas las empresas
    if user.role == 'super_admin':
        return True
    
    # Otros usuarios solo pueden acceder a su propia empresa
    if user.company != company:
        raise ValidationError('No tienes acceso a esta empresa')
    
    return True
