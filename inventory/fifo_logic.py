from django.utils import timezone
from datetime import timedelta
from .models import Batch, Product

class FIFOManager:
    
    @staticmethod
    def get_fifo_batches(product, min_quantity=0):
        batches = Batch.objects.filter(
            product=product,
            quantity__gt=min_quantity
        )
        
        today = timezone.now().date()
        batches = batches.extra(
            select={
                'priority': """
                    CASE 
                        WHEN expiry_date < %s THEN 1
                        WHEN expiry_date <= %s THEN 2
                        ELSE 3
                    END
                """,
            },
            select_params=(today, today + timedelta(days=7))
        ).order_by('priority', 'expiry_date', 'received_date')
        
        return batches
    
    @staticmethod
    def allocate_quantity(product, quantity_needed):
        allocations = []
        remaining = quantity_needed
        
        batches = FIFOManager.get_fifo_batches(product)
        
        for batch in batches:
            if remaining <= 0:
                break
            
            take_quantity = min(batch.quantity, remaining)
            allocations.append((batch, take_quantity))
            remaining -= take_quantity
        
        if remaining > 0:
            return None
        
        return allocations
    
    @staticmethod
    def get_expiry_forecast(days=30):
        today = timezone.now().date()
        forecast_date = today + timedelta(days=days)
        
        batches = Batch.objects.filter(
            quantity__gt=0,
            expiry_date__lte=forecast_date
        ).select_related('product')
        
        forecast = []
        for batch in batches:
            days_left = (batch.expiry_date - today).days
            forecast.append({
                'batch': batch,
                'days_left': days_left,
                'urgency': 'critical' if days_left < 0 else 'warning' if days_left <= 7 else 'normal'
            })
        
        return sorted(forecast, key=lambda x: x['days_left'])
    
    @staticmethod
    def calculate_fifo_cost(product, quantity):
        allocations = FIFOManager.allocate_quantity(product, quantity)
        
        if not allocations:
            return None
        
        total_cost = sum(batch.purchase_price * qty for batch, qty in allocations)
        return total_cost