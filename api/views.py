from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from catalogo.models import Categoria, Juego, Pedido
from .serializers import CategoriaSerializer, JuegoSerializer, PedidoSerializer


class CategoriaViewSet(viewsets.ReadOnlyModelViewSet):
    """Categorías del catálogo (lectura pública)."""
    queryset = Categoria.objects.all().order_by('nombre')
    serializer_class = CategoriaSerializer


class JuegoViewSet(viewsets.ReadOnlyModelViewSet):
    """Juegos disponibles para la venta (lectura pública).

    Un juego no disponible o inexistente responde 404 en el detalle.

    El listado se puede filtrar por categoría y buscar por nombre, y ambos
    parámetros se pueden usar a la vez:
    /api/juegos/?categoria=2&buscar=catan
    """
    serializer_class = JuegoSerializer

    def get_queryset(self):
        juegos = (Juego.objects.select_related('categoria')
                  .filter(disponible=True).order_by('id'))

        # El filtro y la búsqueda solo se aplican al listado, no al detalle.
        if self.action == 'list':
            categoria = self.request.query_params.get('categoria', '').strip()
            if categoria:
                # Un valor que no es un número no coincide con ninguna categoría.
                juegos = juegos.filter(categoria_id=categoria) if categoria.isdigit() else juegos.none()

            buscar = self.request.query_params.get('buscar', '').strip()
            if buscar:
                juegos = juegos.filter(nombre__icontains=buscar)
        return juegos


class PedidoViewSet(viewsets.ModelViewSet):
    """Pedidos de la cuenta autenticada.

    Solo se puede listar, ver el detalle y crear. Los pedidos no se modifican
    ni se eliminan por la API (responde 405). Un pedido ajeno responde 404.
    """
    serializer_class = PedidoSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        return (Pedido.objects.select_related('juego')
                .filter(usuario=self.request.user).order_by('-fecha'))
