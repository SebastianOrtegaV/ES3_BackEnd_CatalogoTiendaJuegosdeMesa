from rest_framework import serializers

from catalogo.models import Categoria, Juego, Pedido


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ['id', 'nombre']


class JuegoSerializer(serializers.ModelSerializer):
    # Nombre legible de la categoría, en vez de solo su id.
    categoria = serializers.CharField(source='categoria.nombre', read_only=True)
    agotado = serializers.BooleanField(read_only=True)
    # Con el request en el contexto, DRF entrega la dirección completa (con dominio).
    imagen = serializers.ImageField(read_only=True)

    class Meta:
        model = Juego
        fields = [
            'id', 'nombre', 'categoria', 'descripcion', 'precio', 'jugadores',
            'edad_minima', 'stock', 'agotado', 'disponible', 'imagen',
        ]
        # Por la API solo se modifican precio, stock y disponible (el staff, con PATCH).
        read_only_fields = ['nombre', 'descripcion', 'jugadores', 'edad_minima']


class PedidoSerializer(serializers.ModelSerializer):
    """Pedido de la cuenta autenticada.

    Solo se reciben juego, telefono y cantidad. El dueño sale del token y el
    nombre y el correo salen de la cuenta, igual que en el sitio.
    """
    juego_nombre = serializers.CharField(source='juego.nombre', read_only=True)
    total = serializers.IntegerField(read_only=True)
    total_clp = serializers.CharField(read_only=True)

    class Meta:
        model = Pedido
        fields = [
            'id', 'codigo', 'juego', 'juego_nombre', 'nombre', 'email',
            'telefono', 'cantidad', 'total', 'total_clp', 'fecha',
        ]
        read_only_fields = ['codigo', 'nombre', 'email', 'fecha']

    # Mismas reglas que el formulario del sitio (catalogo/forms.py)
    def validate(self, datos):
        if not self.context['request'].user.email:
            raise serializers.ValidationError(
                'Tu cuenta no tiene un correo registrado, por lo que no puede hacer pedidos.')
        juego = datos['juego']
        cantidad = datos['cantidad']
        if not juego.disponible:
            raise serializers.ValidationError({'juego': 'Este juego no está disponible.'})
        if juego.stock <= 0:
            raise serializers.ValidationError({'juego': 'Este juego está agotado.'})
        if cantidad < 1 or cantidad > 5:
            raise serializers.ValidationError({'cantidad': 'La cantidad debe estar entre 1 y 5.'})
        if cantidad > juego.stock:
            raise serializers.ValidationError(
                {'cantidad': f'Solo quedan {juego.stock} unidades disponibles.'})
        return datos

    def create(self, datos):
        usuario = self.context['request'].user
        juego = datos['juego']
        pedido = Pedido.objects.create(
            usuario=usuario,
            nombre=usuario.get_full_name() or usuario.username,
            email=usuario.email,
            **datos,
        )
        juego.stock -= pedido.cantidad
        juego.save()
        return pedido
