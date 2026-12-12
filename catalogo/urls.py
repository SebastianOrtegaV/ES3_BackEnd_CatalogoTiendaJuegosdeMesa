from django.urls import path
from . import views

app_name = 'catalogo'

urlpatterns = [
    path('', views.lista_juegos, name='lista_juegos'),
    path('juego/<int:pk>/', views.detalle_juego, name='detalle_juego'),
    path('mis-pedidos/', views.mis_pedidos, name='mis_pedidos'),
    path('comprobante/<str:codigo>/', views.comprobante, name='comprobante'),
]