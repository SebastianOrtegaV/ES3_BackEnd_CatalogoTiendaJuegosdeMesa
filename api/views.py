from rest_framework import viewsets

from catalogo.models import Categoria, Juego
from .serializers import CategoriaSerializer, JuegoSerializer


class CategoriaViewSet(viewsets.ReadOnlyModelViewSet):
    """Categorías del catálogo (lectura pública)."""
    queryset = Categoria.objects.all().order_by('nombre')
    serializer_class = CategoriaSerializer


class JuegoViewSet(viewsets.ReadOnlyModelViewSet):
    """Juegos disponibles para la venta (lectura pública).

    Un juego no disponible o inexistente responde 404 en el detalle.
    """
    serializer_class = JuegoSerializer

    def get_queryset(self):
        return (Juego.objects.select_related('categoria')
                .filter(disponible=True).order_by('id'))
