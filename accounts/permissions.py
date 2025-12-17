from rest_framework import permissions


class IsSuperAdmin(permissions.BasePermission):
    """Permite acceso solo a super_admins"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'super_admin'


class IsAdminCliente(permissions.BasePermission):
    """Permite acceso a admin_cliente"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'admin_cliente'


class IsGerente(permissions.BasePermission):
    """Permite acceso a gerente"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'gerente'


class IsVendedor(permissions.BasePermission):
    """Permite acceso a vendedor"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'vendedor'


class IsClienteFinal(permissions.BasePermission):
    """Permite acceso a cliente_final"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'cliente_final'


class IsOwnerOrSuperAdmin(permissions.BasePermission):
    """Permite acceso al propietario o super_admin"""
    def has_object_permission(self, request, view, obj):
        if request.user.is_superuser or request.user.role == 'super_admin':
            return True
        
        # Verificar si el objeto pertenece a la empresa del usuario
        if hasattr(obj, 'company') and obj.company == request.user.company:
            return True
        elif hasattr(obj, 'user') and obj.user == request.user:
            return True
        
        return False


class CanManageCompany(permissions.BasePermission):
    """Permite a admin_cliente gestionar su empresa"""
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        # Super_admin puede gestionar cualquier empresa
        if request.user.role == 'super_admin':
            return True
        
        # Admin_cliente solo puede gestionar su empresa
        if request.user.role == 'admin_cliente':
            return True
        
        return False


class CanManageInventory(permissions.BasePermission):
    """Permite gestionar inventario a admin_cliente y gerente"""
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        roles = ['admin_cliente', 'gerente']
        return request.user.role in roles


class CanMakeSales(permissions.BasePermission):
    """Permite hacer ventas a vendedor, gerente y admin_cliente"""
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        roles = ['vendedor', 'gerente', 'admin_cliente']
        return request.user.role in roles


class CanViewReports(permissions.BasePermission):
    """Permite ver reportes a gerente y admin_cliente"""
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        roles = ['gerente', 'admin_cliente']
        return request.user.role in roles


class CanModifyPrices(permissions.BasePermission):
    """Permite modificar precios solo a admin_cliente y gerente"""
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        # Solo admin_cliente y gerente pueden modificar precios
        roles = ['admin_cliente', 'gerente']
        return request.user.role in roles


class CanManageSuppliers(permissions.BasePermission):
    """Permite gestionar proveedores a gerente y admin_cliente"""
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        roles = ['gerente', 'admin_cliente']
        return request.user.role in roles



class IsSameCompany(permissions.BasePermission):
    """Verifica que el usuario pertenece a la misma empresa que el objeto"""
    def has_object_permission(self, request, view, obj):
        if not request.user.is_authenticated:
            return False
        
        # Super_admin puede acceder a todo
        if request.user.role == 'super_admin':
            return True
        
        # Verificar que el objeto pertenece a la empresa del usuario
        if hasattr(obj, 'company'):
            return obj.company == request.user.company
        elif hasattr(obj, 'user') and hasattr(obj.user, 'company'):
            return obj.user.company == request.user.company
        
        return False



class CanViewInventory(permissions.BasePermission):
    """Permite ver inventario a vendedor, gerente y admin_cliente"""
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        roles = ['vendedor', 'gerente', 'admin_cliente']
        return request.user.role in roles


class IsGerenteOrAdminCliente(permissions.BasePermission):
    """Permite acceso a gerente o admin_cliente"""
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        roles = ['gerente', 'admin_cliente']
        return request.user.role in roles
