#!/usr/bin/env python
"""Script para crear datos de prueba para TemucoSoft S.A."""

import os
import sys
import django
from decimal import Decimal
from datetime import datetime, timedelta
import random

# Configurar Django
sys.path.append('/home/elena/Escritorio/Backen4')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'temuchosoft_backend.settings')
django.setup()



from accounts.models import User
from companies.models import Company
from products.models import Product
from suppliers.models import Supplier
from inventory.models import Inventory, InventoryMovement, Branch
from sales.models import Sale, SaleItem
from orders.models import Order, OrderItem

from subscriptions.models import Subscription, PlanFeature

def create_test_data():
    """Crear datos de prueba para el sistema"""
    
    print("Creando datos de prueba para TemucoSoft S.A...")
    
    # 1. Crear empresa de prueba
    company, created = Company.objects.get_or_create(
        name="Tienda Demo SpA",
        defaults={
            'rut': "76.123.456-7",
            'address': "Av. Bernardo O'Higgins 1234, Temuco",
            'phone': "+56912345678",
            'email': "contacto@tiendademo.cl",
            'is_active': True
        }
    )
    if created:
        print(f"✓ Empresa creada: {company.name}")
    
    # 2. Crear usuarios de prueba
    users_data = [
        {
            'username': 'admin_tienda',
            'email': 'admin@tiendademo.cl',
            'role': 'admin_cliente',
            'first_name': 'Juan',
            'last_name': 'Pérez'
        },
        {
            'username': 'gerente_tienda',
            'email': 'gerente@tiendademo.cl',
            'role': 'gerente',
            'first_name': 'María',
            'last_name': 'González'
        },
        {
            'username': 'vendedor1',
            'email': 'vendedor1@tiendademo.cl',
            'role': 'vendedor',
            'first_name': 'Carlos',
            'last_name': 'Rodríguez'
        },
        {
            'username': 'vendedor2',
            'email': 'vendedor2@tiendademo.cl',
            'role': 'vendedor',
            'first_name': 'Ana',
            'last_name': 'Martínez'
        }
    ]
    
    for user_data in users_data:
        user, created = User.objects.get_or_create(
            username=user_data['username'],
            defaults={
                'email': user_data['email'],
                'role': user_data['role'],
                'first_name': user_data['first_name'],
                'last_name': user_data['last_name'],
                'password': 'demo123',
                'company': company,
                'rut': f"{random.randint(10, 99)}.{random.randint(100, 999)}.{random.randint(100, 999)}-{random.randint(0, 9)}"
            }
        )
        if created:
            user.set_password('demo123')
            user.save()
            print(f"✓ Usuario creado: {user.username} ({user.get_role_display()})")
    

    # 3. Crear características de plan
    plan_features_data = [
        {
            'plan': 'estandar',
            'feature_type': 'max_branches',
            'feature_value': '3',
            'description': 'Máximo 3 sucursales'
        },
        {
            'plan': 'estandar',
            'feature_type': 'max_products',
            'feature_value': '1000',
            'description': 'Máximo 1000 productos'
        },
        {
            'plan': 'estandar',
            'feature_type': 'max_users',
            'feature_value': '10',
            'description': 'Máximo 10 usuarios'
        },
        {
            'plan': 'estandar',
            'feature_type': 'reports',
            'feature_value': 'true',
            'description': 'Reportes básicos'
        }
    ]
    
    for feature_data in plan_features_data:

        feature, created = PlanFeature.objects.get_or_create(
            plan=feature_data['plan'],
            feature_type=feature_data['feature_type'],
            defaults={
                'feature_value': feature_data['feature_value'],
                'description': feature_data['description']
            }
        )
        if created:
            print(f"✓ Característica de plan creada: {feature.get_plan_display()} - {feature.get_feature_type_display()}")
    
    # 4. Crear suscripción para la empresa
    subscription, created = Subscription.objects.get_or_create(
        company=company,
        defaults={
            'plan_name': 'estandar',
            'start_date': datetime.now().date(),
            'end_date': datetime.now().date() + timedelta(days=365),
            'active': True
        }
    )
    if created:
        print(f"✓ Suscripción creada para {company.name}")
    
    # 5. Crear productos de prueba
    productos_data = [
        {
            'sku': 'PROD001',
            'name': 'Smartphone Samsung Galaxy A54',
            'description': 'Smartphone Android con cámara triple',
            'price': Decimal('299990'),
            'cost': Decimal('199990'),
            'category': 'Electrónicos'
        },
        {
            'sku': 'PROD002',
            'name': 'Laptop HP Pavilion 15',
            'description': 'Laptop para trabajo y estudio',
            'price': Decimal('599990'),
            'cost': Decimal('399990'),
            'category': 'Computación'
        },
        {
            'sku': 'PROD003',
            'name': 'Mouse Inalámbrico Logitech',
            'description': 'Mouse ergonómico inalámbrico',
            'price': Decimal('24990'),
            'cost': Decimal('12990'),
            'category': 'Accesorios'
        },
        {
            'sku': 'PROD004',
            'name': 'Audífonos Bluetooth Sony',
            'description': 'Audífonos con cancelación de ruido',
            'price': Decimal('89990'),
            'cost': Decimal('59990'),
            'category': 'Audio'
        },
        {
            'sku': 'PROD005',
            'name': 'Tablet iPad 10.9"',
            'description': 'Tablet para entretenimiento y productividad',
            'price': Decimal('449990'),
            'cost': Decimal('299990'),
            'category': 'Tablets'
        }
    ]
    
    productos = []
    for prod_data in productos_data:
        producto, created = Product.objects.get_or_create(
            sku=prod_data['sku'],
            defaults={
                'name': prod_data['name'],
                'description': prod_data['description'],
                'price': prod_data['price'],
                'cost': prod_data['cost'],
                'category': prod_data['category'],
                'company': company
            }
        )
        productos.append(producto)
        if created:
            print(f"✓ Producto creado: {producto.name}")
    
    # 6. Crear proveedores
    suppliers_data = [
        {
            'name': 'Distribuidora Tech SpA',
            'rut': '76.987.654-3',
            'contact_person': 'Pedro Silva',
            'phone': '+56987654321',
            'email': 'ventas@distribuidora-tech.cl',
            'address': 'Las Condes, Santiago'
        },
        {
            'name': 'Importadora Digital Ltda',
            'rut': '88.123.456-2',
            'contact_person': 'Carmen López',
            'phone': '+56911223344',
            'email': 'contacto@importadora.cl',
            'address': 'Providencia, Santiago'
        }
    ]
    
    for sup_data in suppliers_data:
        supplier, created = Supplier.objects.get_or_create(
            name=sup_data['name'],
            defaults={
                'rut': sup_data['rut'],
                'contact_person': sup_data['contact_person'],
                'phone': sup_data['phone'],
                'email': sup_data['email'],
                'address': sup_data['address'],
                'company': company
            }
        )
        if created:
            print(f"✓ Proveedor creado: {supplier.name}")
    

    # 7. Crear sucursal
    branch, created = Branch.objects.get_or_create(
        name="Sucursal Principal",
        company=company,
        defaults={
            'address': company.address,
            'phone': company.phone,
            'email': company.email,
            'is_active': True
        }
    )
    if created:
        print(f"✓ Sucursal creada: {branch.name}")
    
    # 8. Crear inventario
    for producto in productos:
        stock_inicial = random.randint(10, 50)
        reorder_point = random.randint(5, 15)
        
        inventory, created = Inventory.objects.get_or_create(
            product=producto,
            branch=branch,
            defaults={
                'stock': stock_inicial,
                'reorder_point': reorder_point
            }
        )
        if created:
            print(f"✓ Inventario creado: {producto.name} - Stock: {stock_inicial}")
    
    # 9. Crear algunas ventas de prueba
    users = User.objects.filter(company=company, role='vendedor')
    if users.exists():
        vendedor = users.first()
        
        for _ in range(5):
            sale = Sale.objects.create(
                branch=branch,
                user=vendedor,
                total=Decimal('0'),
                payment_method='efectivo',
                notes='Venta de prueba'
            )
            
            # Agregar items aleatorios a la venta
            total_sale = Decimal('0')
            for _ in range(random.randint(1, 3)):
                producto = random.choice(productos)
                cantidad = random.randint(1, 3)
                

                SaleItem.objects.create(
                    sale=sale,
                    product=producto,
                    quantity=cantidad,
                    unit_price=producto.price,
                    total_price=producto.price * cantidad
                )
                
                total_sale += producto.price * cantidad
            
            sale.total = total_sale
            sale.save()
            
            # Actualizar inventario
            for item in sale.items.all():
                inventory = Inventory.objects.get(product=item.product, branch=branch)
                inventory.stock -= item.quantity
                inventory.save()
        
        print(f"✓ {5} ventas de prueba creadas")
    
    # 10. Crear algunos pedidos de e-commerce
    for _ in range(3):

        order = Order.objects.create(
            customer_name=f"Cliente {random.randint(1000, 9999)}",
            customer_email=f"cliente{random.randint(100, 999)}@email.com",
            customer_phone=f"+569{random.randint(10000000, 99999999)}",
            customer_address='Dirección de envío de prueba',
            status='pendiente'
        )
        
        total_order = Decimal('0')
        for _ in range(random.randint(1, 2)):
            producto = random.choice(productos)
            cantidad = random.randint(1, 2)
            

            OrderItem.objects.create(
                order=order,
                product=producto,
                quantity=cantidad,
                unit_price=producto.price,
                total_price=producto.price * cantidad
            )
            
            total_order += producto.price * cantidad
        
        order.total = total_order
        order.save()
    
    print(f"✓ {3} pedidos de e-commerce creados")
    
    print("\n¡Datos de prueba creados exitosamente!")
    print("\nCredenciales de acceso:")
    print("- Super Admin: admin / admin123")
    print("- Admin Cliente: admin_tienda / demo123")
    print("- Gerente: gerente_tienda / demo123")
    print("- Vendedor: vendedor1 / demo123")

if __name__ == '__main__':
    create_test_data()
