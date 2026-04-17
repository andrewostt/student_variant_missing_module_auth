from django import forms
from django.forms import BaseInlineFormSet, inlineformset_factory

from accounts.roles import ROLE_ADMIN, ROLE_MANAGER, get_user_role
from .models import Order, OrderItem


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['customer', 'status', 'pickup_point', 'delivery_date']
        widgets = {
            'customer': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'pickup_point': forms.Select(attrs={'class': 'form-control'}),
            'delivery_date': forms.DateTimeInput(
                attrs={'class': 'form-control', 'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.fields['delivery_date'].required = False
        role = get_user_role(user) if user else None
        if role not in {ROLE_ADMIN, ROLE_MANAGER}:
            self.fields.pop('customer')
            self.fields.pop('status')


class OrderItemForm(forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = ['product', 'quantity', 'price']
        widgets = {
            'product': forms.Select(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': 0}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['price'].required = False

    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get('product')
        price = cleaned_data.get('price')
        if product and not price:
            cleaned_data['price'] = product.final_price
        return cleaned_data


class BaseOrderItemFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        has_items = False
        for form in self.forms:
            if not hasattr(form, 'cleaned_data'):
                continue
            if form.cleaned_data and not form.cleaned_data.get('DELETE', False):
                if form.cleaned_data.get('product') and form.cleaned_data.get('quantity'):
                    has_items = True
        if not has_items:
            raise forms.ValidationError('Заказ должен содержать хотя бы одну позицию.')


OrderItemFormSet = inlineformset_factory(
    parent_model=Order,
    model=OrderItem,
    form=OrderItemForm,
    formset=BaseOrderItemFormSet,
    fields=['product', 'quantity', 'price'],
    extra=3,
    can_delete=True,
)
