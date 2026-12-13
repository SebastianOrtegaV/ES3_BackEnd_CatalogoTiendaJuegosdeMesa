from django.urls import path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import CategoriaViewSet, JuegoViewSet, PedidoViewSet

router = DefaultRouter()
router.register('categorias', CategoriaViewSet, basename='categoria')
router.register('juegos', JuegoViewSet, basename='juego')
router.register('pedidos', PedidoViewSet, basename='pedido')

urlpatterns = [
    # Obtiene el token de acceso y el de renovación con usuario y contraseña
    path('token/', TokenObtainPairView.as_view(), name='token_obtener'),
    # Entrega un nuevo token de acceso a partir del token de renovación
    path('token/refresh/', TokenRefreshView.as_view(), name='token_renovar'),
] + router.urls
