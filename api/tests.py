from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from catalogo.models import Categoria, Juego


class ApiPublicaTests(TestCase):
    def setUp(self):
        self.estrategia = Categoria.objects.create(nombre='Estrategia')
        self.familiar = Categoria.objects.create(nombre='Familiar')
        self.catan = Juego.objects.create(
            categoria=self.estrategia, nombre='Catan', precio=24990, stock=10,
            imagen='juegos/catan.jpg')
        self.risk = Juego.objects.create(
            categoria=self.estrategia, nombre='Risk', precio=29990, stock=0)
        self.dixit = Juego.objects.create(
            categoria=self.familiar, nombre='Dixit', precio=19990, stock=5,
            disponible=False)

    def test_categorias_sin_token(self):
        r = self.client.get('/api/categorias/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual([c['nombre'] for c in r.json()], ['Estrategia', 'Familiar'])

    def test_listado_solo_juegos_disponibles(self):
        r = self.client.get('/api/juegos/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual([j['nombre'] for j in r.json()], ['Catan', 'Risk'])

    def test_datos_del_juego(self):
        j = self.client.get('/api/juegos/').json()[0]
        self.assertEqual(j['categoria'], 'Estrategia')
        self.assertEqual(j['precio'], 24990)
        self.assertEqual(j['stock'], 10)
        self.assertFalse(j['agotado'])
        self.assertEqual(j['imagen'], 'http://testserver/media/juegos/catan.jpg')

    def test_juego_sin_stock_figura_agotado(self):
        j = self.client.get(f'/api/juegos/{self.risk.pk}/').json()
        self.assertTrue(j['agotado'])
        self.assertIsNone(j['imagen'])

    def test_detalle_de_juego_disponible(self):
        r = self.client.get(f'/api/juegos/{self.catan.pk}/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['nombre'], 'Catan')

    def test_detalle_no_disponible_o_inexistente_da_404(self):
        self.assertEqual(self.client.get(f'/api/juegos/{self.dixit.pk}/').status_code, 404)
        self.assertEqual(self.client.get('/api/juegos/9999/').status_code, 404)

    def test_escritura_sin_token_es_rechazada(self):
        datos = {'nombre': 'Nuevo', 'precio': 1000}
        for url in ('/api/juegos/', '/api/categorias/'):
            self.assertIn(self.client.post(url, datos).status_code, (401, 403))
        url = f'/api/juegos/{self.catan.pk}/'
        self.assertIn(self.client.patch(url, {'precio': 1}, content_type='application/json').status_code, (401, 403))
        self.assertIn(self.client.delete(url).status_code, (401, 403))
        self.catan.refresh_from_db()
        self.assertEqual(self.catan.precio, 24990)
