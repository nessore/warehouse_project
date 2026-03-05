from django.db.models.signals import post_migrate
from django.dispatch import receiver
from inventory.models import Product, Batch
from datetime import date, timedelta
import random


def generate_test_data():
    if Product.objects.exists():
        print('📊 Данные уже присутствуют — пропуск генерации.')
        return
    
    categories = ['Электроника', 'Аксессуары', 'Кабели', 'Освещение', 'Блоки питания', 'Периферия', 'Другое']
    units = ['шт', 'кг', 'уп', 'см']
    locations = ['Основной склад', 'Северный склад', 'Южный склад', 'Ячейка A', 'Ячейка B']
    suppliers = ['TechCorp Ltd.', 'ElectroWorld', 'ImportGlobal', 'LocalDistributors', 'FactoryDirect']
    
    print('🧹 Началась генерация тестовых данных...')
    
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
        
        if i % 10 == 0:
            print(f'✅ Создано {i}/50 товаров')
    
    print('\n🎉 Готово!')
    print(f'Создано товаров: {Product.objects.count()}')
    print(f'Создано партий: {Batch.objects.count()}\n')


@receiver(post_migrate)
def init_app(sender, **kwargs):
    generate_test_data()