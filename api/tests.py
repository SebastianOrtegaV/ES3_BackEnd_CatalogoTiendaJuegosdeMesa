from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from rest_framework_simplejwt.tokens import AccessToken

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
            self.assertEqual(self.client.post(url, datos).status_code, 401)
        url = f'/api/juegos/{self.catan.pk}/'
        r = self.client.patch(url, {'precio': 1}, content_type='application/json')
        self.assertEqual(r.status_code, 401)
        self.assertEqual(self.client.delete(url).status_code, 401)
        self.catan.refresh_from_db()
        self.assertEqual(self.catan.precio, 24990)


class ApiFiltrosTests(TestCase):
    def setUp(self):
        self.estrategia = Categoria.objects.create(nombre='Estrategia')
        self.familiar = Categoria.objects.create(nombre='Familiar')
        Juego.objects.create(categoria=self.estrategia, nombre='Catan', precio=24990, stock=10)
        Juego.objects.create(categoria=self.estrategia, nombre='Risk', precio=29990, stock=3)
        Juego.objects.create(categoria=self.familiar, nombre='Catan Junior', precio=15990, stock=4)
        Juego.objects.create(categoria=self.familiar, nombre='Dixit', precio=19990, stock=5)
        Juego.objects.create(categoria=self.familiar, nombre='Dobble', precio=9990, stock=5,
                             disponible=False)

    def nombres(self, query):
        r = self.client.get('/api/juegos/' + query)
        self.assertEqual(r.status_code, 200)
        return [j['nombre'] for j in r.json()]

    def test_filtro_por_categoria(self):
        self.assertEqual(self.nombres(f'?categoria={self.estrategia.pk}'), ['Catan', 'Risk'])

    def test_busqueda_por_nombre_sin_distinguir_mayusculas(self):
        self.assertEqual(self.nombres('?buscar=CATAN'), ['Catan', 'Catan Junior'])

    def test_filtro_y_busqueda_combinados(self):
        self.assertEqual(
            self.nombres(f'?categoria={self.familiar.pk}&buscar=catan'), ['Catan Junior'])

    def test_los_filtros_no_muestran_juegos_no_disponibles(self):
        self.assertEqual(self.nombres(f'?categoria={self.familiar.pk}&buscar=dobble'), [])

    def test_categoria_invalida_no_da_error(self):
        self.assertEqual(self.nombres('?categoria=abc'), [])
        self.assertEqual(self.nombres('?categoria=9999'), [])

    def test_parametros_vacios_listan_todo(self):
        self.assertEqual(len(self.nombres('?categoria=&buscar=')), 4)

    def test_el_detalle_no_se_ve_afectado_por_los_filtros(self):
        pk = Juego.objects.get(nombre='Dixit').pk
        r = self.client.get(f'/api/juegos/{pk}/?buscar=catan')
        self.assertEqual(r.status_code, 200)


class ApiTokensTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('cliente1', 'c1@correo.cl', 'Inacap.2026')

    def obtener_tokens(self, password='Inacap.2026'):
        return self.client.post('/api/token/', {'username': 'cliente1', 'password': password})

    def test_entrega_token_de_acceso_y_de_renovacion(self):
        r = self.obtener_tokens()
        self.assertEqual(r.status_code, 200)
        self.assertIn('access', r.json())
        self.assertIn('refresh', r.json())

    def test_credenciales_incorrectas_dan_401(self):
        self.assertEqual(self.obtener_tokens('incorrecta').status_code, 401)

    def test_token_de_acceso_dura_30_minutos(self):
        access = AccessToken(self.obtener_tokens().json()['access'])
        self.assertEqual(access['exp'] - access['iat'], 30 * 60)

    def test_renueva_el_token_de_acceso(self):
        refresh = self.obtener_tokens().json()['refresh']
        r = self.client.post('/api/token/refresh/', {'refresh': refresh})
        self.assertEqual(r.status_code, 200)
        self.assertIn('access', r.json())

    def test_el_token_de_acceso_no_sirve_para_renovar(self):
        access = self.obtener_tokens().json()['access']
        r = self.client.post('/api/token/refresh/', {'refresh': access})
        self.assertEqual(r.status_code, 401)

    def test_token_valido_se_acepta_en_la_cabecera(self):
        access = self.obtener_tokens().json()['access']
        r = self.client.get('/api/juegos/', HTTP_AUTHORIZATION=f'Bearer {access}')
        self.assertEqual(r.status_code, 200)

    def test_token_vencido_da_401(self):
        token = AccessToken.for_user(self.user)
        token.set_exp(from_time=timezone.now() - timedelta(hours=1), lifetime=timedelta(minutes=30))
        r = self.client.get('/api/juegos/', HTTP_AUTHORIZATION=f'Bearer {token}')
        self.assertEqual(r.status_code, 401)
