from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from products.models import Category, Manufacturer, Product, Supplier, Unit
from .models import Order, OrderItem, OrderStatus, PickupPoint


class OrderAccessTests(TestCase):
    def setUp(self):
        self.client_group = Group.objects.create(name='client')
        self.manager_group = Group.objects.create(name='manager')

        self.client_user = User.objects.create_user(username='client1', password='pass12345')
        self.other_client_user = User.objects.create_user(username='client2', password='pass12345')
        self.manager_user = User.objects.create_user(username='manager1', password='pass12345')
        self.admin_user = User.objects.create_superuser(username='admin1', password='pass12345')

        self.client_user.groups.add(self.client_group)
        self.other_client_user.groups.add(self.client_group)
        self.manager_user.groups.add(self.manager_group)

        category = Category.objects.create(name='Кабели')
        manufacturer = Manufacturer.objects.create(name='ElectroFactory')
        supplier = Supplier.objects.create(name='SupplyCo')
        unit = Unit.objects.create(name='Штука', abbreviation='шт')
        self.product = Product.objects.create(
            name='Кабель питания',
            category=category,
            description='Тестовый товар',
            manufacturer=manufacturer,
            supplier=supplier,
            unit=unit,
            price=Decimal('250.00'),
            quantity=50,
            discount=0,
        )

        self.status, _ = OrderStatus.objects.get_or_create(name='Новый')
        self.pickup, _ = PickupPoint.objects.get_or_create(address='г. Москва, ул. Тестовая, д. 1')

        self.order = Order.objects.create(
            customer=self.client_user,
            status=self.status,
            pickup_point=self.pickup,
        )
        OrderItem.objects.create(order=self.order, product=self.product, quantity=2, price=Decimal('250.00'))

    def test_guest_has_no_access_to_orders(self):
        response = self.client.get(reverse('orders:order_list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_client_sees_only_own_orders(self):
        second_order = Order.objects.create(
            customer=self.other_client_user,
            status=self.status,
            pickup_point=self.pickup,
        )
        OrderItem.objects.create(order=second_order, product=self.product, quantity=1, price=Decimal('250.00'))

        self.client.login(username='client1', password='pass12345')
        response = self.client.get(reverse('orders:order_list'))

        self.assertEqual(response.status_code, 200)
        page_orders = list(response.context['page_obj'].object_list)
        self.assertEqual(page_orders, [self.order])

    def test_client_cannot_edit_foreign_order(self):
        foreign_order = Order.objects.create(
            customer=self.other_client_user,
            status=self.status,
            pickup_point=self.pickup,
        )
        OrderItem.objects.create(order=foreign_order, product=self.product, quantity=1, price=Decimal('250.00'))

        self.client.login(username='client1', password='pass12345')
        response = self.client.get(reverse('orders:order_update', args=[foreign_order.pk]))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('products:product_list'))

    def test_manager_can_access_all_orders(self):
        self.client.login(username='manager1', password='pass12345')
        response = self.client.get(reverse('orders:order_list'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['page_obj'].paginator.count, 1)
