from django import forms
from .models import Pedido


class PedidoForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = ['telefono', 'cantidad']

    def __init__(self, *args, juego, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.juego = juego
        self.usuario = usuario

    def clean(self):
        datos = super().clean()
        # El correo del pedido se toma de la cuenta, así que la cuenta debe tenerlo.
        if self.usuario is not None and not self.usuario.email:
            raise forms.ValidationError(
                'Tu cuenta no tiene un correo registrado, por lo que no puede hacer pedidos.')
        return datos

    def clean_cantidad(self):
        cantidad = self.cleaned_data['cantidad']
        if cantidad < 1 or cantidad > 5:
            raise forms.ValidationError('La cantidad debe estar entre 1 y 5.')
        if self.juego.stock <= 0:
            raise forms.ValidationError('Este juego está agotado.')
        if cantidad > self.juego.stock:
            raise forms.ValidationError(
                f'Solo quedan {self.juego.stock} unidades disponibles.')
        return cantidad