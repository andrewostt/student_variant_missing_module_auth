ROLE_GUEST = 'guest'
ROLE_CLIENT = 'client'
ROLE_MANAGER = 'manager'
ROLE_ADMIN = 'admin'


def get_user_role(user):
    if not user or not user.is_authenticated:
        return ROLE_GUEST
    if user.is_superuser:
        return ROLE_ADMIN
    if user.groups.filter(name__in=['admin', 'admins', 'Администраторы']).exists():
        return ROLE_ADMIN
    if user.groups.filter(name__in=['manager', 'managers', 'Менеджеры']).exists():
        return ROLE_MANAGER
    if user.groups.filter(name__in=['client', 'clients', 'Клиенты']).exists():
        return ROLE_CLIENT
    return ROLE_GUEST


def can_view_orders(user):
    return get_user_role(user) in {ROLE_CLIENT, ROLE_MANAGER, ROLE_ADMIN}


def can_create_orders(user):
    return can_view_orders(user)
