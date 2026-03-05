from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta


class Product(models.Model):
    
    CATEGORY_CHOICES = [
        ('Электроника', 'Электроника'),
        ('Аксессуары', 'Аксессуары'),
        ('Кабели', 'Кабели'),
        ('Освещение', 'Освещение'),
        ('Блоки питания', 'Блоки питания'),
        ('Периферия', 'Периферия'),
        ('Другое', 'Другое'),
    ]
    
    name = models.CharField(max_length=200, verbose_name="Название товара")
    category = models.CharField(
        max_length=100, 
        choices=CATEGORY_CHOICES, 
        default='Другое',
        blank=True, 
        null=True, 
        verbose_name="Категория"
    )
    sku = models.CharField(max_length=50, blank=True, null=True, verbose_name="Артикул")
    unit = models.CharField(max_length=20, default="шт", verbose_name="Единица измерения")
    min_stock = models.DecimalField(max_digits=10, decimal_places=2, default=0, blank=True, null=True, verbose_name="Минимальный запас")
    description = models.TextField(blank=True, null=True, verbose_name="Описание")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    
    class Meta:
        verbose_name = "Товар"
        verbose_name_plural = "Товары"
        ordering = ['name']
        
    def __str__(self):
        return self.name
    
    @property
    def total_quantity(self):
        return sum(batch.quantity for batch in self.batches.all())


class Batch(models.Model):
    
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='batches', verbose_name="Товар")
    batch_number = models.CharField(max_length=100, verbose_name="Номер партии")
    quantity = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Количество")
    location = models.CharField(max_length=100, blank=True, null=True, verbose_name="Ячейка хранения")
    expiry_date = models.DateField(verbose_name="Срок годности")
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Цена закупки")
    production_date = models.DateField(blank=True, null=True, verbose_name="Дата производства")
    supplier = models.CharField(max_length=200, blank=True, null=True, verbose_name="Поставщик")
    document_number = models.CharField(max_length=100, blank=True, null=True, verbose_name="Номер накладной")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Кто добавил")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата изменения")
    
    class Meta:
        verbose_name = "Партия"
        verbose_name_plural = "Партии"
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.product.name} — №{self.batch_number}"
    
    @property
    def is_expired(self):
        return self.expiry_date < timezone.now().date()
    
    @property
    def is_expiring_soon(self):
        now = timezone.now().date()
        threshold = now + timedelta(days=7)
        return self.expiry_date <= threshold and not self.is_expired


class Movement(models.Model):
    
    MOVEMENT_TYPE_CHOICES = [
        ('IN', 'Приход'),
        ('OUT', 'Расход'),
        ('WRITEOFF', 'Списание'),
    ]
    
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name='movements', verbose_name="Партия")
    quantity = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Количество")
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_TYPE_CHOICES, verbose_name="Тип операции")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Кто создал")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата операции")
    notes = models.TextField(blank=True, null=True, verbose_name="Примечание")
    
    class Meta:
        verbose_name = "Операция"
        verbose_name_plural = "Операции"
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.get_movement_type_display()} | {self.batch.product.name} ({self.quantity})"