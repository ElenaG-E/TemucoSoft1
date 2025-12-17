# TemucoSoft - Sistema de E-commerce

## Descripción
Sistema de comercio electrónico completo desarrollado para TemucoSoft, con funcionalidades de catálogo de productos, carrito de compras, gestión de usuarios y procesamiento de pedidos.

## Características Principales

### 🛍️ Catálogo de Productos
- Visualización de productos con imágenes
- Búsqueda y filtrado por categoría
- Detalle de productos con información completa
- Precios en formato chileno (CLP)

### 🛒 Carrito de Compras
- Agregar/quitar productos
- Modificar cantidades
- Cálculo automático de totales
- Persistencia en localStorage

### 👥 Gestión de Usuarios
- Registro de nuevos usuarios
- Inicio de sesión
- Validación de formularios
- Cuentas de prueba disponibles

### 📋 Gestión de Pedidos
- Lista de pedidos del usuario
- Filtrado por estado
- Detalles completos del pedido
- Impresión de facturas

### 🎨 Diseño Responsivo
- Interfaz moderna y profesional
- Totalmente responsivo
- Animaciones y transiciones
- Compatible con móviles y tablets

## Estructura del Proyecto

```
├── templates/shop/
│   ├── base.html              # Template base
│   ├── home.html              # Página de inicio
│   ├── products.html          # Catálogo de productos
│   ├── cart.html              # Carrito de compras
│   ├── login.html             # Inicio de sesión
│   ├── register.html          # Registro de usuarios
│   └── orders.html            # Lista de pedidos
├── static/
│   ├── css/
│   │   ├── style.css          # Estilos principales
│   │   ├── home.css           # Estilos página inicio
│   │   ├── products.css       # Estilos catálogo
│   │   ├── cart.css           # Estilos carrito
│   │   ├── auth.css           # Estilos autenticación
│   │   └── orders.css         # Estilos pedidos
│   └── js/
│       ├── app.js             # Funciones globales
│       ├── home.js            # JavaScript página inicio
│       ├── products.js        # JavaScript catálogo
│       ├── cart.js            # JavaScript carrito
│       ├── auth.js            # JavaScript autenticación
│       ├── register.js        # JavaScript registro
│       └── orders.js          # JavaScript pedidos
└── shop/
    ├── urls.py                # URLs del módulo shop
    └── views.py               # Vistas del módulo shop
```

## URLs del Sistema

| URL | Descripción | Estado |
|-----|-------------|--------|
| `/shop/` | Página de inicio | ✅ Implementado |
| `/shop/products/` | Catálogo de productos | ✅ Implementado |
| `/shop/cart/` | Carrito de compras | ✅ Implementado |
| `/shop/login/` | Inicio de sesión | ✅ Implementado |
| `/shop/register/` | Registro de usuarios | ✅ Implementado |
| `/shop/orders/` | Lista de pedidos | ✅ Implementado |

## Instalación y Configuración

### 1. Verificar Entorno Virtual
```bash
# Activar el entorno virtual
source temuchosoft_env/bin/activate

# Verificar que Django esté instalado
python -m django --version
```

### 2. Aplicar Migraciones
```bash
python manage.py migrate
```

### 3. Ejecutar el Servidor
```bash
python manage.py runserver
```

### 4. Acceder al Sistema
Abrir navegador en: `http://127.0.0.1:8000/shop/`

## Cuentas de Prueba

### Administrador/Cliente
- **Usuario:** `admin_tienda`
- **Contraseña:** `demo123`

### Vendedor
- **Usuario:** `vendedor1`
- **Contraseña:** `demo123`

## Funcionalidades por Página

### 🏠 Página de Inicio (`/shop/`)
- Hero section con llamada a la acción
- Productos destacados
- Categorías principales
- Características de la empresa

### 📱 Catálogo (`/shop/products/`)
- Lista de productos con paginación
- Búsqueda en tiempo real
- Filtro por categoría
- Vista detallada de productos

### 🛒 Carrito (`/shop/cart/`)
- Lista de productos en el carrito
- Modificación de cantidades
- Cálculo de envío (gratis sobre $50,000)
- Formulario de checkout

### 🔐 Inicio de Sesión (`/shop/login/`)
- Formulario de autenticación
- Toggle para mostrar/ocultar contraseña
- Cuentas de prueba automáticas
- Redirección después del login

### 📝 Registro (`/shop/register/`)
- Formulario completo de registro
- Validación en tiempo real
- Formateo automático de RUT chileno
- Validación de contraseñas

### 📋 Pedidos (`/shop/orders/`)
- Lista de pedidos del usuario
- Filtro por estado
- Búsqueda por número de pedido
- Detalles completos del pedido
- Impresión de facturas

## Tecnologías Utilizadas

### Frontend
- **HTML5** - Estructura semántica
- **CSS3** - Estilos modernos con Flexbox/Grid
- **JavaScript ES6+** - Funcionalidad interactiva
- **Bootstrap 5** - Framework CSS
- **Font Awesome** - Iconografía

### Backend
- **Django 4.x** - Framework web
- **SQLite** - Base de datos
- **Django Templates** - Motor de plantillas

### Características Técnicas
- **Responsive Design** - Adaptable a todos los dispositivos
- **LocalStorage** - Persistencia del carrito
- **AJAX** - Carga asíncrona de datos
- **Form Validation** - Validación client-side y server-side
- **SEO Friendly** - Estructura optimizada para buscadores

## APIs y Endpoints

El sistema incluye endpoints para:
- `GET /api/products/` - Lista de productos
- `GET /api/products/{id}/` - Detalle de producto
- `GET /api/orders/` - Lista de pedidos
- `POST /api/orders/` - Crear nuevo pedido
- `POST /api/auth/login/` - Autenticación

## Funcionalidades Avanzadas

### 🛒 Gestión del Carrito
- Almacenamiento local persistente
- Sincronización automática con el backend
- Notificaciones de producto agregado
- Cálculo automático de totales y envío

### 🔍 Búsqueda y Filtrado
- Búsqueda en tiempo real
- Filtros por categoría
- Ordenamiento por precio
- Paginación inteligente

### 📱 Experiencia Móvil
- Navegación optimizada para touch
- Menú hamburguesa
- Botones de tamaño apropiado
- Formularios móviles

### 🎨 Animaciones y UX
- Transiciones suaves
- Loading states
- Feedback visual
- Animaciones de carga

## Mantenimiento y Soporte

### Logs del Sistema
- Archivo de log: `server.log`
- Errores Django en consola
- Notificaciones JavaScript en frontend

### Base de Datos
- SQLite para desarrollo
- Comandos de migración disponibles
- Backup automático recomendado

## Próximas Mejoras

### Funcionalidades Planificadas
- [ ] Integración con pasarelas de pago
- [ ] Sistema de inventario en tiempo real
- [ ] Notificaciones por email
- [ ] Chat de soporte al cliente
- [ ] Programa de fidelidad
- [ ] Recomendaciones de productos

### Mejoras Técnicas
- [ ] Tests automatizados
- [ ] Optimización de imágenes
- [ ] CDN para archivos estáticos
- [ ] PWA (Progressive Web App)
- [ ] API REST completa

## Soporte Técnico

Para soporte técnico o consultas sobre el sistema:
- Documentación técnica disponible en el código
- Comentarios detallados en templates y JavaScript
- Estructura modular para fácil mantenimiento

---

**TemucoSoft E-commerce v1.0**  
*Sistema desarrollado con las mejores prácticas de desarrollo web*

