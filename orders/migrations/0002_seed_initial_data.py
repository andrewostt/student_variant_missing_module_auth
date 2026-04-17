from django.db import migrations


def seed_initial_data(apps, schema_editor):
    OrderStatus = apps.get_model('orders', 'OrderStatus')
    PickupPoint = apps.get_model('orders', 'PickupPoint')

    for status_name in ['Новый', 'В обработке', 'Готов к выдаче', 'Выдан', 'Отменён']:
        OrderStatus.objects.get_or_create(name=status_name)

    for address in [
        'г. Москва, ул. Тверская, д. 10',
        'г. Москва, пр-т Мира, д. 81',
        'г. Санкт-Петербург, Невский пр-т, д. 25',
    ]:
        PickupPoint.objects.get_or_create(address=address)


def rollback_initial_data(apps, schema_editor):
    OrderStatus = apps.get_model('orders', 'OrderStatus')
    PickupPoint = apps.get_model('orders', 'PickupPoint')
    OrderStatus.objects.filter(name__in=['Новый', 'В обработке', 'Готов к выдаче', 'Выдан', 'Отменён']).delete()
    PickupPoint.objects.filter(
        address__in=[
            'г. Москва, ул. Тверская, д. 10',
            'г. Москва, пр-т Мира, д. 81',
            'г. Санкт-Петербург, Невский пр-т, д. 25',
        ]
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_initial_data, rollback_initial_data),
    ]
