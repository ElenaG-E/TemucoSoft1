from django.urls import path
from .views import StockReportView, SalesReportView, SupplierReportView

app_name = 'reports'

urlpatterns = [
    # Reportes específicos
    path('stock/', StockReportView.as_view(), name='stock-report'),
    path('sales/', SalesReportView.as_view(), name='sales-report'),
    path('suppliers/', SupplierReportView.as_view(), name='supplier-report'),
]
