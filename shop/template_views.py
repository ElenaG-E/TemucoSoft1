from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json


def home_view(request):
    """Vista para la página principal del e-commerce"""
    return render(request, 'shop/home.html')


def products_view(request):
    """Vista para la página de productos"""
    return render(request, 'shop/products.html')


def cart_view(request):
    """Vista para la página del carrito"""
    return render(request, 'shop/cart.html')


def orders_view(request):
    """Vista para la página de pedidos"""
    return render(request, 'shop/orders.html')


def register_view(request):
    """Vista para la página de registro"""
    return render(request, 'shop/register.html')




def login_view(request):
    """Vista para la página de login"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        if username and password:
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                login(request, user)
                messages.success(request, f'Bienvenido {user.username}!')
                return redirect('shop_templates:home')
            else:
                messages.error(request, 'Usuario o contraseña incorrectos.')
        else:
            messages.error(request, 'Por favor completa todos los campos.')
    
    return render(request, 'shop/login.html')


def logout_view(request):
    """Vista para logout"""
    from django.contrib.auth import logout
    logout(request)
    return redirect('shop_templates:home')


def contact_view(request):
    """Vista para la página de contacto"""
    return render(request, 'shop/contact.html')


@login_required
def user_dashboard(request):
    """Dashboard del usuario autenticado"""
    return render(request, 'shop/home.html')


def api_products(request):
    """API endpoint para productos"""
    from products.models import Product
    from products.serializers import ProductSerializer
    
    products = Product.objects.filter(is_active=True)
    serializer = ProductSerializer(products, many=True)
    return JsonResponse(serializer.data, safe=False)


def api_cart(request):
    """API endpoint para el carrito"""
    if request.method == 'GET':
        # Obtener carrito del usuario o sesión
        from .models import Cart
        if request.user.is_authenticated:
            cart, created = Cart.objects.get_or_create(user=request.user)
        else:
            session_key = request.session.session_key
            if not session_key:
                request.session.create()
                session_key = request.session.session_key
            cart, created = Cart.objects.get_or_create(session_key=session_key)
        
        from .serializers import CartSerializer
        serializer = CartSerializer(cart)
        return JsonResponse(serializer.data)
    
    elif request.method == 'POST':
        # Agregar item al carrito
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        
        product_id = data.get('product_id')
        quantity = data.get('quantity', 1)
        
        if not product_id:
            return JsonResponse({'error': 'product_id required'}, status=400)
        
        from .models import Cart, CartItem
        from products.models import Product
        
        if request.user.is_authenticated:
            cart, created = Cart.objects.get_or_create(user=request.user)
        else:
            session_key = request.session.session_key
            if not session_key:
                request.session.create()
                session_key = request.session.session_key
            cart, created = Cart.objects.get_or_create(session_key=session_key)
        
        try:
            product = Product.objects.get(id=product_id, is_active=True)
        except Product.DoesNotExist:
            return JsonResponse({'error': 'Product not found'}, status=404)
        
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={'quantity': quantity}
        )
        
        if not created:
            cart_item.quantity += quantity
            cart_item.save()
        
        from .serializers import CartSerializer
        serializer = CartSerializer(cart)
        return JsonResponse({
            'message': 'Product added to cart',
            'cart': serializer.data
        })


def api_auth_login(request):
    """API endpoint para login"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return JsonResponse({'error': 'Username and password required'}, status=400)
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            return JsonResponse({
                'message': 'Login successful',
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'role': user.role
                }
            })
        else:
            return JsonResponse({'error': 'Invalid credentials'}, status=401)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


def api_auth_logout(request):
    """API endpoint para logout"""
    from django.contrib.auth import logout
    logout(request)
    return JsonResponse({'message': 'Logout successful'})



def api_auth_register(request):
    """API endpoint para registro"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        first_name = data.get('first_name', '')
        last_name = data.get('last_name', '')
        
        if not username or not email or not password:
            return JsonResponse({'error': 'Username, email and password required'}, status=400)
        
        from accounts.models import User
        
        if User.objects.filter(username=username).exists():
            return JsonResponse({'error': 'Username already exists'}, status=400)
        
        if User.objects.filter(email=email).exists():
            return JsonResponse({'error': 'Email already exists'}, status=400)
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            role='cliente_final'
        )
        
        return JsonResponse({
            'message': 'User created successfully',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email
            }
        })
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)




@login_required
def super_admin_dashboard(request):
    """Vista para el dashboard del super admin"""
    # Verificar que el usuario sea super_admin
    if not request.user.is_authenticated:
        messages.error(request, 'Debes estar autenticado para acceder.')
        return redirect('shop_templates:login')
    
    if request.user.role != 'super_admin':
        messages.error(request, 'No tienes permisos para acceder al dashboard de super admin.')
        return redirect('shop_templates:home')
    
    return render(request, 'shop/super_admin_dashboard.html')


def super_admin_dashboard_fixed(request):
    """Dashboard para super admin - versión sin formularios HTML"""
    return render(request, 'shop/super_admin_dashboard_fixed.html')



def test_modals_view(request):
    """Vista para probar la funcionalidad de modales sin autenticación"""
    return render(request, 'shop/test_modals.html')



def simple_dashboard_view(request):
    """Vista para el dashboard simple sin autenticación"""
    return render(request, 'shop/simple_dashboard.html')


def test_simple_view(request):
    """Vista para probar modales sin autenticación"""
    return render(request, 'shop/test_simple.html')

