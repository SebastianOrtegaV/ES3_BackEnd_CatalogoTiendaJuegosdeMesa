from rest_framework import serializers

from catalogo.models import Categoria, Juego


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
