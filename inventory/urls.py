from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('products/', views.product_list, name='product_list'),
    path('add-product/', views.add_product, name='add_product'),
    path('edit-product/<int:product_id>/', views.edit_product, name='edit_product'),
    path('delete-product/<int:product_id>/', views.delete_product, name='delete_product'),
    path('problematic/', views.problematic_products, name='problematic_products'),
    path('batches/', views.batch_list, name='batch_list'),
    path('incoming/', views.incoming, name='incoming'),
    path('outgoing/', views.outgoing, name='outgoing'),
    path('writeoff/', views.writeoff, name='writeoff'),
    path('reports/', views.reports, name='reports'),
    
    path('export-products-excel/', views.export_products_excel, name='export_products_excel'),
    path('export-batches-excel/', views.export_batches_excel, name='export_batches_excel'),
    path('export-movements-excel/', views.export_movements_excel, name='export_movements_excel'),
    path('export-products-pdf/', views.export_products_pdf, name='export_products_pdf'),
    path('export-report-pdf/', views.export_report_pdf, name='export_report_pdf'),
]