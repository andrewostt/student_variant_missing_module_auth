from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from products.models import Product

User = get_user_model()


class OrderStatus(models.Model):
    name = models.CharField(max_length=50, unique=True, verbose_name='Статус')

    class Meta:
        verbose_name = 'Статус заказа'
        verbose_name_plural = 'Статусы заказов'
        ordering = ['name']

    def __str__(self):
        return self.name


class PickupPoint(models.Model):
    address = models.CharField(max_length=300, unique=True, verbose_name='Адрес пункта выдачи')

    class Meta:
        verbose_name = 'Пункт выдачи'
        verbose_name_plural = 'Пункты выдачи'
        ordering = ['address']

    def __str__(self):
        return self.address


class Order(models.Model):
    order_number = models.CharField(max_length=50, unique=True, verbose_name='Номер заказа')
    order_date = models.DateTimeField(default=timezone.now, verbose_name='Дата заказа')
    delivery_date = models.DateTimeField(blank=True, null=True, verbose_name='Дата выдачи')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders', verbose_name='Клиент')
    status = models.ForeignKey(OrderStatus, on_delete=models.PROTECT, verbose_name='Статус')
    pickup_point = models.ForeignKey(PickupPoint, on_delete=models.PROTECT, verbose_name='Пункт выдачи')

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-order_date']

    def __str__(self):
        return f'{self.order_number}'

    @property
    def total_amount(self):
        return sum(item.subtotal for item in self.items.all())

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = self._generate_order_number()
        super().save(*args, **kwargs)

    @staticmethod
    def _generate_order_number():
        now = timezone.now()
        prefix = now.strftime('ORD-%Y%m%d')
        last_order = (
            Order.objects.filter(order_number__startswith=prefix)
            .order_by('-order_number')
            .first()
        )
        if not last_order:
            return f'{prefix}-001'
        last_sequence = int(last_order.order_number.split('-')[-1])
        return f'{prefix}-{last_sequence + 1:03d}'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', verbose_name='Заказ')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='order_items', verbose_name='Товар')
    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name='Количество',
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='Цена',
    )

    class Meta:
        verbose_name = 'Позиция заказа'
        verbose_name_plural = 'Позиции заказа'
        constraints = [
            models.UniqueConstraint(
                fields=['order', 'product'],
                name='orders_orderitem_order_product_uniq',
            ),
        ]

    def __str__(self):
        return f'{self.product} x {self.quantity}'

    @property
    def subtotal(self):
        return self.quantity * self.price
