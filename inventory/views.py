from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Q, F
from django.utils import timezone
from datetime import timedelta
from .models import Product, Batch, Movement
from .forms import ProductForm, IncomingForm, OutgoingForm, WriteOffForm
from decimal import Decimal
from django.http import HttpResponse
import openpyxl
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.units import cm
from datetime import datetime


def staff_required(view_func):
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not request.user.is_staff:
            messages.warning(request, 'У вас недостаточно прав для выполнения этой операции!')
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


@login_required
def dashboard(request):
    now = timezone.now().date()
    
    total_products = Product.objects.count()
    total_batches = Batch.objects.count()
    
    total_data = Batch.objects.aggregate(
        total_quantity=Sum('quantity', default=0),
        total_value=Sum(F('quantity') * F('purchase_price'), default=0)
    )
    
    total_quantity = total_data['total_quantity'] or 0
    total_value = total_data['total_value'] or 0
    
    expiring_batches = Batch.objects.filter(
        expiry_date__gte=now,
        expiry_date__lte=now + timedelta(days=7)
    ).select_related('product').order_by('expiry_date')[:5]
    
    expired_batches = Batch.objects.filter(expiry_date__lt=now).select_related('product').order_by('expiry_date')[:5]
    
    context = {
        'total_products': total_products,
        'total_batches': total_batches,
        'total_quantity': total_quantity,
        'total_value': total_value,
        'expiring_batches': expiring_batches,
        'expired_batches': expired_batches,
        'user_is_admin': request.user.is_staff,
    }
    
    return render(request, 'inventory/dashboard.html', context)


@login_required
def product_list(request):
    products = Product.objects.all()
    search = request.GET.get('search', '')
    category = request.GET.get('category', '')
    
    if search:
        products = products.filter(name__icontains=search)
    
    if category:
        products = products.filter(category=category)
    
    context = {
        'products': products,
        'categories': dict(Product.CATEGORY_CHOICES),
        'selected_category': category,
        'search_query': search,
    }
    
    return render(request, 'inventory/product_list.html', context)


@staff_required
@login_required
def add_product(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save()
            messages.success(request, f'✅ Товар "{product.name}" успешно создан!')
            return redirect('product_list')
    else:
        form = ProductForm()
    
    context = {'form': form}
    return render(request, 'inventory/add_product.html', context)

@staff_required
@login_required
def edit_product(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, f'✅ Товар "{product.name}" успешно обновлён!')
            return redirect('product_list')
    else:
        form = ProductForm(instance=product)
    
    context = {'form': form, 'product': product}
    return render(request, 'inventory/edit_product.html', context)

@staff_required
@login_required
def delete_product(request, product_id):
    """Удаление товара с подтверждением"""
    product = get_object_or_404(Product, id=product_id)
    
    has_batches = Batch.objects.filter(product=product).exists()
    
    if request.method == 'POST':
        product_name = product.name
        product.delete()
        messages.success(request, f'🗑 Товар "{product_name}" успешно удалён!')
        return redirect('product_list')
    
    context = {'product': product, 'has_batches': has_batches}
    return render(request, 'inventory/confirm_delete.html', context)


@login_required
def problematic_products(request):
    now = timezone.now().date()
    threshold = now + timedelta(days=7)
    
    problem_batches = Batch.objects.filter(
        Q(expiry_date__gte=now, expiry_date__lte=threshold) | Q(expiry_date__lt=now)
    ).select_related('product').order_by('expiry_date')
    
    context = {
        'problem_batches': problem_batches,
        'current_date': now
    }
    
    return render(request, 'inventory/problematic_products.html', context)


@login_required
def batch_list(request):
    batches = Batch.objects.select_related('product').all()
    search = request.GET.get('search', '')
    
    if search:
        batches = batches.filter(Q(product__name__icontains=search) | Q(batch_number__icontains=search))
    
    context = {'batches': batches, 'status': '', 'now': timezone.now().date()}
    return render(request, 'inventory/batch_list.html', context)


@staff_required
@login_required
def incoming(request):
    if request.method == 'POST':
        form = IncomingForm(request.POST)
        if form.is_valid():
            batch = form.save(commit=False)
            batch.created_by = request.user
            batch.quantity = Decimal(str(batch.quantity))
            if hasattr(batch, 'purchase_price'):
                batch.purchase_price = Decimal(str(batch.purchase_price))
            batch.save()
            
            Movement.objects.create(
                batch=batch,
                quantity=batch.quantity,
                movement_type='IN',
                created_by=request.user,
                notes=f"Приход: {batch.product.name}"
            )
            
            messages.success(request, 'Товар успешно принят на склад!')
            return redirect('dashboard')
    else:
        form = IncomingForm()
    
    return render(request, 'inventory/incoming.html', {'form': form})


@staff_required
@login_required
def outgoing(request):
    if request.method == 'POST':
        form = OutgoingForm(request.POST)
        if form.is_valid():
            selected_batch_id = request.POST.get('selected_batch_id')
            
            if selected_batch_id:
                batch = Batch.objects.get(id=selected_batch_id)
                requested_qty = Decimal(str(form.cleaned_data['quantity']))
                
                if batch.quantity >= requested_qty:
                    batch.quantity -= requested_qty
                    
                    if batch.quantity <= 0:
                        batch.delete()
                    else:
                        batch.save()
                    
                    Movement.objects.create(
                        batch=batch,
                        quantity=requested_qty,
                        movement_type='OUT',
                        created_by=request.user,
                        notes=f"Отгрузка: {batch.product.name}"
                    )
                    
                    messages.success(request, f'{requested_qty} шт. успешно отгружены')
                    return redirect('outgoing')
                else:
                    messages.error(request, 'Недостаточно остатка!')
            else:
                messages.error(request, 'Выберите партию!')
    else:
        form = OutgoingForm()
    
    return render(request, 'inventory/outgoing.html', {'form': form})


@staff_required
@login_required
def writeoff(request):
    if request.method == 'POST':
        form = WriteOffForm(request.POST)
        if form.is_valid():
            batch = get_object_or_404(Batch, id=form.cleaned_data['batch'].id)
            qty = Decimal(str(form.cleaned_data['quantity']))
            
            if batch.quantity >= qty:
                reason = form.cleaned_data['reason']
                batch.quantity -= qty
                
                if batch.quantity <= 0:
                    batch.delete()
                else:
                    batch.save()
                
                Movement.objects.create(
                    batch=batch,
                    quantity=qty,
                    movement_type='WRITEOFF',
                    created_by=request.user,
                    notes=f"Списание: {batch.product.name} — причина: {reason}"
                )
                
                messages.success(request, 'Товар успешно списан!')
                return redirect('dashboard')
            else:
                messages.error(request, 'Недостаточно остатка!')
    else:
        form = WriteOffForm()
    
    return render(request, 'inventory/writeoff.html', {'form': form})


@login_required
def reports(request):
    movements = Movement.objects.select_related('batch__product', 'created_by').all().order_by('-created_at')
    context = {'movements': movements}
    return render(request, 'inventory/reports.html', context)

@login_required
def export_products_excel(request):
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="tovary_{datetime.now().strftime("%Y%m%d_%H%M")}.xlsx"'
    
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Товары"
    
    headers = ['№', 'Название', 'Артикул', 'Категория', 'Ед.изм.', 'Остаток', 'Мин.запас']
    sheet.append(headers)
    
    for cell in sheet[1]:
        cell.font = openpyxl.styles.Font(bold=True, color="FFFFFF")
        cell.fill = openpyxl.styles.PatternFill(start_color="366092", fill_type="solid")
    
    products = Product.objects.all()
    for idx, product in enumerate(products, start=2):
        sheet.append([
            idx - 1,
            product.name,
            product.sku or '—',
            product.get_category_display() or '—',
            product.unit,
            float(product.total_quantity),
            float(product.min_stock or 0)
        ])
    
    for column in sheet.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        sheet.column_dimensions[column_letter].width = min(max_length + 2, 50)
    
    workbook.save(response)
    return response


@login_required
def export_batches_excel(request):
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="partii_{datetime.now().strftime("%Y%m%d_%H%M")}.xlsx"'
    
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Партии"
    
    headers = ['№', 'Товар', 'Номер партии', 'Количество', 'Ячейка', 'Срок годности', 'Статус']
    sheet.append(headers)
    
    for cell in sheet[1]:
        cell.font = openpyxl.styles.Font(bold=True, color="FFFFFF")
        cell.fill = openpyxl.styles.PatternFill(start_color="366092", fill_type="solid")
    
    batches = Batch.objects.select_related('product').all()
    for idx, batch in enumerate(batches, start=2):
        status = 'Просрочено' if batch.is_expired else ('Истекает' if batch.is_expiring_soon else 'Актуально')
        sheet.append([
            idx - 1,
            batch.product.name,
            batch.batch_number,
            float(batch.quantity),
            batch.location or '—',
            batch.expiry_date.strftime('%d.%m.%Y'),
            status
        ])
    
    for column in sheet.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        sheet.column_dimensions[column_letter].width = min(max_length + 2, 50)
    
    workbook.save(response)
    return response


@login_required
def export_movements_excel(request):
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="operacii_{datetime.now().strftime("%Y%m%d_%H%M")}.xlsx"'
    
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Операции"
    
    headers = ['№', 'Дата', 'Тип', 'Товар', 'Партия', 'Количество', 'Кто выполнил']
    sheet.append(headers)
    
    for cell in sheet[1]:
        cell.font = openpyxl.styles.Font(bold=True, color="FFFFFF")
        cell.fill = openpyxl.styles.PatternFill(start_color="366092", fill_type="solid")
    
    movements = Movement.objects.select_related('batch__product', 'created_by').all().order_by('-created_at')
    for idx, movement in enumerate(movements, start=2):
        sheet.append([
            idx - 1,
            movement.created_at.strftime('%d.%m.%Y %H:%M'),
            movement.get_movement_type_display(),
            movement.batch.product.name,
            movement.batch.batch_number,
            float(movement.quantity),
            movement.created_by.username if movement.created_by else 'Система'
        ])
    
    for column in sheet.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        sheet.column_dimensions[column_letter].width = min(max_length + 2, 50)
    
    workbook.save(response)
    return response

@login_required
def export_products_pdf(request):
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="tovary_{datetime.now().strftime("%Y%m%d_%H%M")}.pdf"'
    
    doc = SimpleDocTemplate(response, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
    elements = []
    styles = getSampleStyleSheet()
    
    title = Paragraph("<b>Отчёт по товарам — StockFlow</b>", styles['Heading1'])
    elements.append(title)
    elements.append(Spacer(1, 0.5*cm))
    
    date_text = Paragraph(f"Дата формирования: {datetime.now().strftime('%d.%m.%Y %H:%M')}", styles['Normal'])
    elements.append(date_text)
    elements.append(Spacer(1, 0.5*cm))
    
    products = Product.objects.all()
    data = [['№', 'Название', 'Артикул', 'Категория', 'Остаток']]
    
    for idx, product in enumerate(products, start=1):
        data.append([
            str(idx),
            product.name[:25],
            product.sku or '—',
            product.get_category_display() or '—',
            str(product.total_quantity)
        ])
    
    table = Table(data, colWidths=[1*cm, 5*cm, 3*cm, 4*cm, 3*cm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#366092')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    
    elements.append(table)
    elements.append(Spacer(1, 1*cm))
    
    total = Paragraph(f"<b>Всего товаров:</b> {products.count()} шт.", styles['Normal'])
    elements.append(total)
    
    doc.build(elements)
    return response


@login_required
def export_report_pdf(request):
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="otchet_skald_{datetime.now().strftime("%Y%m%d_%H%M")}.pdf"'
    
    doc = SimpleDocTemplate(response, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
    elements = []
    styles = getSampleStyleSheet()
    
    title = Paragraph("<b>Отчёт по складу — StockFlow</b>", styles['Heading1'])
    elements.append(title)
    elements.append(Spacer(1, 0.5*cm))
    
    date_text = Paragraph(f"Дата формирования: {datetime.now().strftime('%d.%m.%Y %H:%M')}", styles['Normal'])
    elements.append(date_text)
    elements.append(Spacer(1, 1*cm))
    
    total_products = Product.objects.count()
    total_batches = Batch.objects.count()
    total_quantity = sum(batch.quantity for batch in Batch.objects.all())
    
    stats_data = [
        ['Показатель', 'Значение'],
        ['Всего товаров', str(total_products)],
        ['Всего партий', str(total_batches)],
        ['Общий остаток', f"{float(total_quantity)} шт."],
    ]
    
    stats_table = Table(stats_data, colWidths=[8*cm, 6*cm])
    stats_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#366092')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    
    elements.append(stats_table)
    doc.build(elements)
    return response