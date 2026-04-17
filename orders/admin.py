from django.contrib import admin

from .models import Order, OrderItem, OrderStatus, PickupPoint


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'customer', 'status', 'order_date', 'delivery_date')
    list_filter = ('status', 'order_date')
    search_fields = ('order_number', 'customer__username', 'customer__first_name', 'customer__last_name')
    inlines = [OrderItemInline]


admin.site.register(OrderStatus)
admin.site.register(PickupPoint)
