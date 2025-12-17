#!/usr/bin/env python
"""Script para verificar usuarios y crear super_admin si es necesario"""

import os
import sys
import django

# Configurar Django
sys.path.append('/home/elena/Escritorio/Backen4')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'temuchosoft_backend.settings')
django.setup()

from accounts.models import User
from companies.models import Company

def check_and_create_super_admin():
    """Verificar y crear super_admin si no existe"""
    
    print("=== VERIFICACIÓN DE USUARIOS Y EMPRESAS ===\n")
    
    # Verificar si existe super_admin
    super_admin = User.objects.filter(role='super_admin').first()
    if super_admin:
        print(f"✓ Super Admin encontrado: {super_admin.username}")
    else:
        print("✗ Super Admin no encontrado - Creando...")
        super_admin = User.objects.create_superuser(
            username='admin',
            email='admin@temuchosoft.cl',
            password='admin123'
        )
        print(f"✓ Super Admin creado: {super_admin.username}")
    
    # Verificar empresas existentes
    companies = Company.objects.all()
    print(f"\nEmpresas existentes: {companies.count()}")
    for company in companies:
        print(f"  - {company.name} ({company.rut})")
    
    # Verificar usuarios por rol
    print(f"\nUsuarios por rol:")
    roles = ['super_admin', 'admin_cliente', 'gerente', 'vendedor', 'cliente_final']
    for role in roles:
        users = User.objects.filter(role=role)
        print(f"  {role}: {users.count()}")
        for user in users:
            company_name = user.company.name if user.company else "Sin empresa"
            print(f"    - {user.username} ({company_name})")
    
    print("\n=== VERIFICACIÓN COMPLETADA ===")

if __name__ == '__main__':
    check_and_create_super_admin()
