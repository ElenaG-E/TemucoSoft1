


from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db import models
from django.db.models import Q, F, Sum, Count
from django.utils import timezone

from .models import Report, ReportTemplate
from .serializers import (
    ReportSerializer, ReportCreateSerializer, ReportUpdateSerializer,
    ReportListSerializer, ReportTemplateSerializer, ReportTemplateCreateSerializer,
    ReportTemplateUpdateSerializer, ReportTemplateListSerializer,
    StockReportSerializer, SalesReportSerializer, ProfitReportSerializer,
    SupplierReportSerializer, InventoryMovementReportSerializer,
    CustomerAnalysisSerializer
)
from accounts.permissions import IsGerenteOrAdminCliente


class ReportViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de reportes"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ReportCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ReportUpdateSerializer
        elif self.action == 'list':
            return ReportListSerializer
        return ReportSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update']:
            permission_classes = [permissions.IsAuthenticated, IsGerenteOrAdminCliente]
        else:
            permission_classes = [permissions.IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Filtrar reportes según el rol del usuario"""
        user = self.request.user
        
        if user.is_superuser or user.role == 'super_admin':
            return Report.objects.all()
        elif user.company:
            return Report.objects.filter(company=user.company)
        else:
            return Report.objects.none()
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['user'] = self.request.user
        return context
    
    def perform_create(self, serializer):
        """Crear reporte asociado al usuario actual"""
        serializer.save(generated_by=self.request.user)
    
    @action(detail=True, methods=['get'])
    def generate(self, request, pk=None):
        """Generar datos de un reporte específico"""
        report = self.get_object()
        
        # Verificar permisos
        if (request.user.company and 
            report.company != request.user.company and 
            not request.user.is_superuser):
            return Response({'error': 'Acceso denegado'}, status=403)
        
        # Generar datos según el tipo de reporte
        if report.report_type == 'stock':
            data = self._generate_stock_report(report)
        elif report.report_type == 'sales':
            data = self._generate_sales_report(report)
        elif report.report_type == 'profit':
            data = self._generate_profit_report(report)
        elif report.report_type == 'suppliers':
            data = self._generate_supplier_report(report)
        elif report.report_type == 'inventory_movement':
            data = self._generate_inventory_movement_report(report)
        elif report.report_type == 'customer_analysis':
            data = self._generate_customer_analysis_report(report)
        else:
            return Response({'error': 'Tipo de reporte no válido'}, status=400)
        
        # Actualizar datos del reporte
        report.data = data
        report.save()
        
        return Response({
            'report_id': report.id,
            'report_type': report.get_report_type_display(),
            'title': report.title,
            'generated_at': report.created_at,
            'data': data
        })
    
    def _generate_stock_report(self, report):
        """Generar reporte de stock"""
        from inventory.models import Inventory
        from products.models import Product
        
        # Filtros de empresa
        if report.company:
            queryset = Inventory.objects.filter(branch__company=report.company)
        else:
            queryset = Inventory.objects.all()
        
        # Aplicar parámetros
        params = report.parameters or {}
        if params.get('branch_id'):
            queryset = queryset.filter(branch_id=params['branch_id'])
        if params.get('category'):
            queryset = queryset.filter(product__category=params['category'])
        
        stock_data = []
        for item in queryset.select_related('product', 'branch').order_by('product__name'):
            stock_data.append({
                'product_id': item.product.id,
                'sku': item.product.sku,
                'name': item.product.name,
                'category': item.product.category,
                'current_stock': item.stock,
                'total_value': float(item.stock * item.product.price),
                'low_stock': item.stock <= item.reorder_point,
                'last_movement': item.last_updated
            })
        
        return stock_data
    
    def _generate_sales_report(self, report):
        """Generar reporte de ventas"""
        from sales.models import Sale, SaleItem
        
        # Filtros de empresa
        if report.company:
            queryset = Sale.objects.filter(branch__company=report.company)
        else:
            queryset = Sale.objects.all()
        
        # Aplicar parámetros de fecha
        params = report.parameters or {}
        date_from = params.get('date_from')
        date_to = params.get('date_to')
        
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)
        
        # Agrupar por fecha
        from django.db.models import DateField
        from django.db.models.functions import Cast
        
        sales_data = queryset.annotate(
            sale_date=Cast('created_at', DateField())
        ).values('sale_date').annotate(
            total_sales=models.Count('id'),
            total_revenue=models.Sum('total'),
            total_profit=models.Sum('total_items__total_profit')
        ).order_by('-sale_date')
        
        # Agregar promedio de ticket
        result = []
        for day in sales_data:
            day_data = dict(day)
            if day_data['total_sales'] > 0:
                day_data['average_ticket'] = day_data['total_revenue'] / day_data['total_sales']
                # Encontrar producto más vendido
                top_product = SaleItem.objects.filter(
                    sale__in=queryset.filter(
                        created_at__date=day_data['sale_date']
                    )
                ).values('product__name').annotate(
                    total_sold=models.Sum('quantity')
                ).order_by('-total_sold').first()
                
                day_data['top_product'] = top_product['product__name'] if top_product else 'N/A'
            else:
                day_data['average_ticket'] = 0
                day_data['top_product'] = 'N/A'
            
            # Convertir a tipos nativos
            day_data['total_revenue'] = float(day_data['total_revenue'] or 0)
            day_data['total_profit'] = float(day_data['total_profit'] or 0)
            day_data['average_ticket'] = float(day_data['average_ticket'])
            
            result.append(day_data)
        
        return result
    
    def _generate_profit_report(self, report):
        """Generar reporte de ganancias"""
        from sales.models import Sale, SaleItem
        
        # Filtros
        params = report.parameters or {}
        period = params.get('period', 'month')
        
        if period == 'week':
            start_date = timezone.now() - timezone.timedelta(days=7)
        elif period == 'month':
            start_date = timezone.now().replace(day=1)
        else:
            start_date = timezone.now() - timezone.timedelta(days=30)
        
        # Filtros de empresa
        if report.company:
            queryset = Sale.objects.filter(
                branch__company=report.company,
                created_at__gte=start_date
            )
        else:
            queryset = Sale.objects.filter(created_at__gte=start_date)
        
        total_revenue = queryset.aggregate(
            total=models.Sum('total')
        )['total'] or 0
        
        total_cost = SaleItem.objects.filter(
            sale__in=queryset
        ).aggregate(
            total=models.Sum('total_cost')
        )['total'] or 0
        
        total_profit = total_revenue - total_cost
        profit_margin = (total_profit / total_revenue * 100) if total_revenue > 0 else 0
        
        return {
            'period': period,
            'total_revenue': float(total_revenue),
            'total_cost': float(total_cost),
            'total_profit': float(total_profit),
            'profit_margin': float(profit_margin)
        }
    
    def _generate_supplier_report(self, report):
        """Generar reporte de proveedores"""
        from suppliers.models import Supplier, Purchase
        
        # Filtros de empresa
        if report.company:
            queryset = Supplier.objects.filter(company=report.company)
        else:
            queryset = Supplier.objects.all()
        
        supplier_data = []
        for supplier in queryset.select_related('company').prefetch_related('purchases'):
            total_purchases = supplier.purchases.count()
            total_spent = supplier.purchases.aggregate(
                total=models.Sum('total_amount')
            )['total'] or 0
            
            last_purchase = supplier.purchases.order_by('-created_at').first()
            
            supplier_data.append({
                'supplier_id': supplier.id,
                'name': supplier.name,
                'total_purchases': total_purchases,
                'total_spent': float(total_spent),
                'last_purchase': last_purchase.created_at.date() if last_purchase else None
            })
        
        return supplier_data
    
    def _generate_inventory_movement_report(self, report):
        """Generar reporte de movimientos de inventario"""
        from inventory.models import InventoryMovement
        
        # Filtros
        params = report.parameters or {}
        date_from = params.get('date_from')
        date_to = params.get('date_to')
        
        queryset = InventoryMovement.objects.all()
        
        # Filtros de empresa
        if report.company:
            queryset = queryset.filter(inventory__branch__company=report.company)
        
        # Filtros de fecha
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)
        
        movement_data = []
        for movement in queryset.select_related('inventory__product', 'inventory__branch'):
            movement_data.append({
                'date': movement.created_at.date(),
                'movement_type': movement.get_movement_type_display(),
                'product_name': movement.inventory.product.name,
                'quantity': movement.quantity,
                'reference': f"{movement.reference_type} #{movement.reference_id}",
                'notes': movement.notes or ''
            })
        
        return movement_data
    
    def _generate_customer_analysis_report(self, report):
        """Generar análisis de clientes"""
        from orders.models import Order
        
        # Filtros de empresa
        if report.company:
            queryset = Order.objects.filter(created_at__gte=report.company.created_at)
        else:
            queryset = Order.objects.all()
        
        # Agrupar por email de cliente
        customer_analysis = queryset.values('customer_email').annotate(
            total_orders=models.Count('id'),
            total_revenue=models.Sum('total'),
            avg_order_value=models.Avg('total')
        ).order_by('-total_revenue')
        
        analysis_data = []
        for customer in customer_analysis:
            # Clasificar cliente por valor
            total_revenue = customer['total_revenue'] or 0
            if total_revenue >= 100000:
                customer_type = 'Premium'
            elif total_revenue >= 50000:
                customer_type = 'Regular'
            else:
                customer_type = 'Nuevo'
            
            analysis_data.append({
                'customer_type': customer_type,
                'total_orders': customer['total_orders'],
                'average_order_value': float(customer['avg_order_value'] or 0),
                'total_revenue': float(total_revenue)
            })
        
        return analysis_data


class ReportTemplateViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de plantillas de reportes"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ReportTemplateCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ReportTemplateUpdateSerializer
        elif self.action == 'list':
            return ReportTemplateListSerializer
        return ReportTemplateSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [permissions.IsAuthenticated, IsGerenteOrAdminCliente]
        else:
            permission_classes = [permissions.IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Filtrar plantillas según el rol del usuario"""
        user = self.request.user
        
        if user.is_superuser or user.role == 'super_admin':
            return ReportTemplate.objects.all()
        elif user.company:
            return ReportTemplate.objects.filter(is_active=True)
        else:
            return ReportTemplate.objects.filter(is_active=True)
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['user'] = self.request.user
        return context
    
    def perform_create(self, serializer):
        """Crear plantilla asociada al usuario actual"""
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def generate_report(self, request, pk=None):
        """Generar reporte usando una plantilla"""
        template = self.get_object()
        
        # Crear reporte basado en la plantilla
        report = Report.objects.create(
            report_type=template.report_type,
            title=f"{template.name} - {timezone.now().strftime('%Y-%m-%d %H:%M')}",
            parameters=template.default_parameters,
            company=request.user.company if hasattr(request.user, 'company') else None,
            generated_by=request.user
        )
        

        return Response({
            'message': 'Reporte generado exitosamente',
            'report_id': report.id
        })


class StockReportView(APIView):
    """Vista para reporte de stock"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Generar reporte de stock por sucursal"""
        from inventory.models import Inventory
        from django.db.models import Q
        
        # Filtros
        branch_id = request.query_params.get('branch_id')
        category = request.query_params.get('category')
        low_stock_only = request.query_params.get('low_stock', 'false') == 'true'
        
        # Queryset base
        queryset = Inventory.objects.select_related('product', 'branch')
        
        # Filtros de empresa
        if request.user.company:
            queryset = queryset.filter(branch__company=request.user.company)
        
        # Aplicar filtros
        if branch_id:
            queryset = queryset.filter(branch_id=branch_id)
        if category:
            queryset = queryset.filter(product__category=category)
        if low_stock_only:
            queryset = queryset.filter(stock__lte=models.F('reorder_point'))
        
        # Agrupar por sucursal
        report_data = {}
        for item in queryset.order_by('branch__name', 'product__name'):
            branch_name = item.branch.name
            if branch_name not in report_data:
                report_data[branch_name] = []
            
            report_data[branch_name].append({
                'product_id': item.product.id,
                'sku': item.product.sku,
                'name': item.product.name,
                'current_stock': item.stock,
                'reorder_point': item.reorder_point,
                'needs_reorder': item.stock <= item.reorder_point,
                'category': item.product.category,
                'total_value': float(item.stock * item.product.price)
            })
        
        return Response(report_data)


class SalesReportView(APIView):
    """Vista para reporte de ventas"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Generar reporte de ventas por período"""
        from sales.models import Sale
        from django.db.models import Q
        from django.db.models.functions import TruncDate
        from django.db.models import Sum, Count
        
        # Filtros de fecha
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        
        # Queryset base
        queryset = Sale.objects.all()
        
        # Filtros de empresa
        if request.user.company:
            queryset = queryset.filter(branch__company=request.user.company)
        
        # Aplicar filtros de fecha
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)
        
        # Agrupar por fecha
        daily_sales = queryset.annotate(
            sale_date=TruncDate('created_at')
        ).values('sale_date').annotate(
            total_sales=Count('id'),
            total_revenue=Sum('total'),
            total_profit=Sum('total_items__total_profit')
        ).order_by('-sale_date')
        
        # Calcular totales y promedios
        report_data = []
        for day in daily_sales:
            day_data = dict(day)
            if day_data['total_sales'] > 0:
                day_data['average_ticket'] = day_data['total_revenue'] / day_data['total_sales']
            else:
                day_data['average_ticket'] = 0
            
            # Convertir a tipos nativos
            day_data['total_revenue'] = float(day_data['total_revenue'] or 0)
            day_data['total_profit'] = float(day_data['total_profit'] or 0)
            day_data['average_ticket'] = float(day_data['average_ticket'])
            
            report_data.append(day_data)
        
        return Response({
            'period': f"{date_from} a {date_to}" if date_from and date_to else "Todos los registros",
            'sales': report_data
        })


class SupplierReportView(APIView):
    """Vista para reporte de proveedores"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Generar reporte de proveedores y sus compras"""
        from suppliers.models import Supplier, Purchase
        from django.db.models import Q
        
        # Queryset base
        queryset = Supplier.objects.select_related('company')
        
        # Filtros de empresa
        if request.user.company:
            queryset = queryset.filter(company=request.user.company)
        
        supplier_data = []
        for supplier in queryset.prefetch_related('purchases'):
            total_purchases = supplier.purchases.count()
            total_spent = supplier.purchases.aggregate(
                total=models.Sum('total_amount')
            )['total'] or 0
            
            # Últimas compras
            recent_purchases = supplier.purchases.order_by('-created_at')[:5]
            recent_purchase_data = []
            
            for purchase in recent_purchases:
                recent_purchase_data.append({
                    'date': purchase.created_at.date(),
                    'total_amount': float(purchase.total_amount),
                    'status': purchase.get_status_display()
                })
            
            # Productos asociados
            products = supplier.purchases.values(
                'items__product__name'
            ).distinct()
            
            last_purchase = supplier.purchases.order_by('-created_at').first()
            
            supplier_data.append({
                'supplier_id': supplier.id,
                'name': supplier.name,
                'rut': supplier.rut,
                'contact_person': supplier.contact_person,
                'total_purchases': total_purchases,
                'total_spent': float(total_spent),
                'last_purchase': last_purchase.created_at.date() if last_purchase else None,
                'recent_purchases': recent_purchase_data,
                'products_associated': [p['items__product__name'] for p in products if p['items__product__name']]
            })
        
        return Response(supplier_data)
