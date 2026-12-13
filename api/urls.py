from rest_framework.routers import DefaultRouter

from .views import CategoriaViewSet, JuegoViewSet

router = DefaultRouter()
router.register('categorias', CategoriaViewSet, basename='categoria')
router.register('juegos', JuegoViewSet, basename='juego')

urlpatterns = router.urls
