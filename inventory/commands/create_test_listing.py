from django.core.management.base import BaseCommand
from inventory.models import Product, Batch
from datetime import date, timedelta
import random

class Command(BaseCommand):
    help = 'Генерация тестовых товаров и партий (50 товаров)'
    
    def handle(self, *args, **options):
        existing_products = Product.objects.count()
        existing_batches = Batch.objects.count()
        
        if existing_products > 0 or existing_batches > 0:
            response = input(
                f'⚠️ В базе уже есть данные ({existing_products} товаров, {existing_batches} партий).\n'
                f'Хотите удалить всё и создать заново? (y/n): '
            )
            if response.lower() != 'y':
                self.stdout.write('Отменено.')
                return
        
        self.stdout.write('🧹 Начало генерации данных...')
        created_count = 0
        
        categories = [
            'Электроника', 'Аксессуары', 'Кабели', 'Освещение', 
            'Блоки питания', 'Периферия', 'Другое'
        ]
        
        units = ['шт', 'кг', 'уп', 'см']
        locations = ['Основной склад', 'Северный склад', 'Южный склад', 'Ячейка A', 'Ячейка B']
        suppliers = [
            'TechCorp Ltd.', 'ElectroWorld', 'ImportGlobal', 
            'LocalDistributors', 'FactoryDirect'
        ]
        
        for i in range(1, 51):
            category = random.choice(categories)
            
            product = Product.objects.create(
                name=f'{category} Товар-{i:03d}',
                category=category,
                sku=f'SK-{1000 + i}',
                unit=random.choice(units),
                min_stock=random.randint(5, 20),
                description=f'Тестовый товар категории {category} номер {i}'
            )
            
            num_batches = random.randint(2, 5)
            
            for j in range(num_batches):
                production_date = date.today() - timedelta(days=random.randint(0, 90))
                days_until_expiry = random.randint(-10, 400)
                expiry_date = production_date + timedelta(days=days_until_expiry)
                
                Batch.objects.create(
                    product=product,
                    batch_number=f'BAT-{i:03d}-{j+1}',
                    quantity=float(random.randint(50, 500)),
                    location=random.choice(locations),
                    expiry_date=expiry_date,
                    purchase_price=float(round(random.uniform(10, 500), 2)),
                    production_date=production_date,
                    supplier=random.choice(suppliers),
                    document_number=f'DOC-{1000 + i * 10 + j}'
                )
            
            created_count += 1
            
            if i % 10 == 0:
                self.stdout.write(f'✅ Создано {i}/50 товаров')
        
        total_batches = Batch.objects.count()
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\n🎉 Готово!\n'
                f'Создано товаров: {created_count}\n'
                f'Создано партий: {total_batches}'
            )
        )