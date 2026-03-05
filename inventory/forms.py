from django import forms
from .models import Product, Batch


class ProductForm(forms.ModelForm):
    
    class Meta:
        model = Product
        fields = ['name', 'category', 'sku', 'unit', 'min_stock', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Название товара'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'sku': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Артикул (необязательно)'}),
            'unit': forms.TextInput(attrs={'class': 'form-control', 'value': 'шт'}),
            'min_stock': forms.NumberInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Описание товара'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].choices = [('', 'Выберите категорию')] + list(Product.CATEGORY_CHOICES)


class IncomingForm(forms.ModelForm):
    class Meta:
        model = Batch
        fields = [
            'product', 'batch_number', 'quantity', 'location', 
            'expiry_date', 'purchase_price', 'production_date', 
            'supplier', 'document_number'
        ]
        widgets = {
            'product': forms.Select(attrs={'class': 'form-control'}),
            'batch_number': forms.TextInput(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'expiry_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'purchase_price': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any'}),
            'production_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'supplier': forms.TextInput(attrs={'class': 'form-control'}),
            'document_number': forms.TextInput(attrs={'class': 'form-control'}),
        }


class OutgoingForm(forms.Form):
    selected_batch_id = forms.ChoiceField(label='Партия', required=True)
    quantity = forms.DecimalField(min_value=0.01, decimal_places=2, label='Количество', widget=forms.NumberInput(attrs={'class': 'form-control'}))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}), label='Комментарий')
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        current_batches = Batch.objects.filter(quantity__gt=0).select_related('product')
        choices_list = []
        for batch in current_batches:
            text_display = f"{batch.product.name} (#{batch.batch_number}) — Остаток: {batch.quantity}"
            choices_list.append((str(batch.id), text_display))
        
        if not choices_list:
            choices_list.append(("0", "Нет активных партий на складе"))
            
        self.fields['selected_batch_id'].choices = choices_list


class WriteOffForm(forms.Form):
    batch = forms.ModelChoiceField(
        queryset=Batch.objects.filter(quantity__gt=0).select_related('product'),
        label='Партия', 
        required=True,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    quantity = forms.DecimalField(min_value=0.01, decimal_places=2, label='Количество', widget=forms.NumberInput(attrs={'class': 'form-control'}))
    reason = forms.CharField(widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}), label='Причина списания')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['batch'].queryset = Batch.objects.filter(quantity__gt=0).select_related('product')