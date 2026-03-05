from django.contrib import admin
from .models import Product, Batch, Movement


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'sku', 'unit', 'total_quantity', 'created_at']
    list_filter = ['category', 'created_at']
    search_fields = ['name', 'sku', 'description']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = ['product', 'batch_number', 'quantity', 'location', 'expiry_date', 'is_expired', 'created_at']
    list_filter = ['expiry_date', 'created_at', 'product']
    search_fields = ['batch_number', 'product__name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Movement)
class MovementAdmin(admin.ModelAdmin):
    list_display = ['batch', 'movement_type', 'quantity', 'created_by', 'created_at']
    list_filter = ['movement_type', 'created_at']
    search_fields = ['batch__product__name', 'notes']
    readonly_fields = ['created_at']