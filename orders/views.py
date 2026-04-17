from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.roles import ROLE_ADMIN, ROLE_CLIENT, ROLE_MANAGER, can_create_orders, can_view_orders, get_user_role
from .forms import OrderForm, OrderItemFormSet
from .models import Order, OrderStatus


def _deny_access(request):
    messages.error(request, 'У вас нет прав для выполнения этого действия.')
    return redirect('products:product_list')


def _can_manage_order(user, order):
    role = get_user_role(user)
    if role in {ROLE_ADMIN, ROLE_MANAGER}:
        return True
    return role == ROLE_CLIENT and order.customer_id == user.id


def _default_status():
    return OrderStatus.objects.filter(name__iexact='Новый').first() or OrderStatus.objects.first()


@login_required
def order_list(request):
    if not can_view_orders(request.user):
        return _deny_access(request)

    role = get_user_role(request.user)
    orders = (
        Order.objects.select_related('customer', 'status', 'pickup_point')
        .prefetch_related('items__product')
    )

    if role == ROLE_CLIENT:
        orders = orders.filter(customer=request.user)
        search_query = ''
    else:
        search_query = request.GET.get('search', '')
        if search_query:
            orders = orders.filter(
                Q(order_number__icontains=search_query)
                | Q(customer__username__icontains=search_query)
                | Q(customer__first_name__icontains=search_query)
                | Q(customer__last_name__icontains=search_query)
                | Q(status__name__icontains=search_query)
            )

    paginator = Paginator(orders, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(
        request,
        'orders/order_list.html',
        {
            'page_obj': page_obj,
            'user_role': role,
            'search_query': search_query,
        },
    )


@login_required
def order_create(request):
    if not can_create_orders(request.user):
        return _deny_access(request)

    role = get_user_role(request.user)
    if request.method == 'POST':
        form = OrderForm(request.POST, user=request.user)
        formset = OrderItemFormSet(request.POST, prefix='items')
        if form.is_valid() and formset.is_valid():
            order = form.save(commit=False)
            if role == ROLE_CLIENT:
                order.customer = request.user
                order.status = _default_status()
            elif not order.status:
                order.status = _default_status()
            order.save()
            formset.instance = order
            formset.save()
            messages.success(request, 'Заказ успешно создан.')
            return redirect('orders:order_list')
    else:
        form = OrderForm(user=request.user)
        formset = OrderItemFormSet(prefix='items')

    return render(
        request,
        'orders/order_form.html',
        {
            'form': form,
            'formset': formset,
            'title': 'Создать заказ',
            'submit_text': 'Создать',
            'user_role': role,
        },
    )


@login_required
def order_update(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if not _can_manage_order(request.user, order):
        return _deny_access(request)

    role = get_user_role(request.user)
    if request.method == 'POST':
        form = OrderForm(request.POST, instance=order, user=request.user)
        formset = OrderItemFormSet(request.POST, instance=order, prefix='items')
        if form.is_valid() and formset.is_valid():
            updated_order = form.save(commit=False)
            if role == ROLE_CLIENT:
                updated_order.customer = request.user
            updated_order.save()
            formset.save()
            messages.success(request, 'Заказ успешно обновлён.')
            return redirect('orders:order_list')
    else:
        form = OrderForm(instance=order, user=request.user)
        formset = OrderItemFormSet(instance=order, prefix='items')

    return render(
        request,
        'orders/order_form.html',
        {
            'form': form,
            'formset': formset,
            'order': order,
            'title': f'Редактировать заказ {order.order_number}',
            'submit_text': 'Сохранить',
            'user_role': role,
        },
    )


@login_required
def order_delete(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if not _can_manage_order(request.user, order):
        return _deny_access(request)

    if request.method == 'POST':
        order.delete()
        messages.success(request, 'Заказ успешно удалён.')
        return redirect('orders:order_list')

    return render(
        request,
        'orders/order_confirm_delete.html',
        {
            'order': order,
            'user_role': get_user_role(request.user),
        },
    )
