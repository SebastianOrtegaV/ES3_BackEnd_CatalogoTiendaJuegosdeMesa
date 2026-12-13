from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from rest_framework_simplejwt.tokens import AccessToken

from catalogo.models import Categoria, Juego, Pedido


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


class ApiPedidosTests(TestCase):
    def setUp(self):
        cat = Categoria.objects.create(nombre='Estrategia')
        self.catan = Juego.objects.create(categoria=cat, nombre='Catan', precio=24990, stock=10)
        self.risk = Juego.objects.create(categoria=cat, nombre='Risk', precio=29990, stock=0)
        self.dixit = Juego.objects.create(categoria=cat, nombre='Dixit', precio=19990, stock=5,
                                          disponible=False)
        self.ana = User.objects.create_user('ana', 'ana@correo.cl', 'Inacap.2026',
                                            first_name='Ana', last_name='Soto')
        self.beto = User.objects.create_user('beto', 'beto@correo.cl', 'Inacap.2026')
        self.p_ana = Pedido.objects.create(juego=self.catan, usuario=self.ana, nombre='Ana Soto',
                                           email='ana@correo.cl', telefono='1', cantidad=1)
        self.p_ana2 = Pedido.objects.create(juego=self.catan, usuario=self.ana, nombre='Ana Soto',
                                            email='ana@correo.cl', telefono='1', cantidad=2)
        self.p_beto = Pedido.objects.create(juego=self.catan, usuario=self.beto, nombre='beto',
                                            email='beto@correo.cl', telefono='1', cantidad=3)

    def cabecera(self, usuario='ana'):
        r = self.client.post('/api/token/', {'username': usuario, 'password': 'Inacap.2026'})
        return {'HTTP_AUTHORIZATION': f"Bearer {r.json()['access']}"}

    def crear(self, datos, usuario='ana'):
        return self.client.post('/api/pedidos/', datos, **self.cabecera(usuario))

    def test_sin_token_da_401(self):
        self.assertEqual(self.client.get('/api/pedidos/').status_code, 401)
        self.assertEqual(self.client.get(f'/api/pedidos/{self.p_ana.pk}/').status_code, 401)
        self.assertEqual(self.client.post('/api/pedidos/', {}).status_code, 401)

    def test_lista_solo_los_pedidos_propios_del_mas_reciente_al_mas_antiguo(self):
        r = self.client.get('/api/pedidos/', **self.cabecera())
        self.assertEqual(r.status_code, 200)
        self.assertEqual([p['id'] for p in r.json()], [self.p_ana2.pk, self.p_ana.pk])

    def test_detalle_propio_y_ajeno(self):
        r = self.client.get(f'/api/pedidos/{self.p_ana.pk}/', **self.cabecera())
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['codigo'], self.p_ana.codigo)
        r = self.client.get(f'/api/pedidos/{self.p_beto.pk}/', **self.cabecera())
        self.assertEqual(r.status_code, 404)

    def test_crea_pedido_a_nombre_del_token_y_descuenta_stock(self):
        r = self.crear({'juego': self.catan.pk, 'telefono': '+56911112222', 'cantidad': 2})
        self.assertEqual(r.status_code, 201)
        pedido = Pedido.objects.get(codigo=r.json()['codigo'])
        self.assertEqual(pedido.usuario, self.ana)
        self.assertEqual(pedido.nombre, 'Ana Soto')
        self.assertEqual(pedido.email, 'ana@correo.cl')
        self.assertEqual(r.json()['total'], 49980)
        self.catan.refresh_from_db()
        self.assertEqual(self.catan.stock, 8)

    def test_el_duenio_no_se_toma_de_los_datos_enviados(self):
        r = self.crear({'juego': self.catan.pk, 'telefono': '1', 'cantidad': 1,
                        'usuario': self.beto.pk, 'nombre': 'Otro', 'email': 'otro@correo.cl'})
        self.assertEqual(r.status_code, 201)
        pedido = Pedido.objects.get(codigo=r.json()['codigo'])
        self.assertEqual(pedido.usuario, self.ana)
        self.assertEqual(pedido.nombre, 'Ana Soto')
        self.assertEqual(pedido.email, 'ana@correo.cl')

    def test_validaciones_responden_400_con_mensaje_y_no_guardan(self):
        casos = [
            ({'juego': self.catan.pk, 'telefono': '1', 'cantidad': 0}, 'cantidad', 'entre 1 y 5'),
            ({'juego': self.catan.pk, 'telefono': '1', 'cantidad': 6}, 'cantidad', 'entre 1 y 5'),
            ({'juego': self.risk.pk, 'telefono': '1', 'cantidad': 1}, 'juego', 'agotado'),
            ({'juego': self.dixit.pk, 'telefono': '1', 'cantidad': 1}, 'juego', 'no está disponible'),
            ({'juego': 9999, 'telefono': '1', 'cantidad': 1}, 'juego', ''),
            ({'telefono': '1', 'cantidad': 1}, 'juego', ''),
            ({'juego': self.catan.pk, 'cantidad': 1}, 'telefono', ''),
        ]
        antes = Pedido.objects.count()
        for datos, campo, texto in casos:
            r = self.crear(datos)
            self.assertEqual(r.status_code, 400, datos)
            self.assertIn(campo, r.json(), datos)
            self.assertIn(texto, str(r.json()[campo]), datos)
        self.assertEqual(Pedido.objects.count(), antes)
        self.catan.refresh_from_db()
        self.assertEqual(self.catan.stock, 10)

    def test_no_se_puede_superar_el_stock(self):
        self.catan.stock = 2
        self.catan.save()
        r = self.crear({'juego': self.catan.pk, 'telefono': '1', 'cantidad': 3})
        self.assertEqual(r.status_code, 400)
        self.assertIn('Solo quedan 2 unidades disponibles.', str(r.json()['cantidad']))

    def test_los_pedidos_no_se_modifican_ni_eliminan(self):
        url = f'/api/pedidos/{self.p_ana.pk}/'
        h = self.cabecera()
        self.assertEqual(self.client.put(url, {}, content_type='application/json', **h).status_code, 405)
        self.assertEqual(self.client.patch(url, {}, content_type='application/json', **h).status_code, 405)
        self.assertEqual(self.client.delete(url, **h).status_code, 405)
        self.assertEqual(self.client.delete('/api/pedidos/', **h).status_code, 405)


class ApiStaffTests(TestCase):
    def setUp(self):
        cat = Categoria.objects.create(nombre='Estrategia')
        self.catan = Juego.objects.create(categoria=cat, nombre='Catan', precio=24990, stock=10)
        self.risk = Juego.objects.create(categoria=cat, nombre='Risk', precio=29990, stock=0)
        self.dixit = Juego.objects.create(categoria=cat, nombre='Dixit', precio=19990, stock=5,
                                          disponible=False)
        User.objects.create_user('bodega', 'b@correo.cl', 'Inacap.2026', is_staff=True)
        User.objects.create_user('cliente1', 'c1@correo.cl', 'Inacap.2026')

    def cabecera(self, usuario):
        r = self.client.post('/api/token/', {'username': usuario, 'password': 'Inacap.2026'})
        return {'HTTP_AUTHORIZATION': f"Bearer {r.json()['access']}"}

    def patch(self, juego, datos, usuario=None):
        extra = self.cabecera(usuario) if usuario else {}
        return self.client.patch(f'/api/juegos/{juego.pk}/', datos,
                                 content_type='application/json', **extra)

    def test_staff_modifica_precio_stock_y_disponibilidad(self):
        r = self.patch(self.catan, {'precio': 19990, 'stock': 3, 'disponible': False}, 'bodega')
        self.assertEqual(r.status_code, 200)
        self.catan.refresh_from_db()
        self.assertEqual((self.catan.precio, self.catan.stock, self.catan.disponible),
                         (19990, 3, False))

    def test_staff_repone_stock_de_un_juego_agotado(self):
        self.assertTrue(self.client.get(f'/api/juegos/{self.risk.pk}/').json()['agotado'])
        r = self.patch(self.risk, {'stock': 8}, 'bodega')
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()['agotado'])

    def test_solo_se_modifican_precio_stock_y_disponible(self):
        self.patch(self.catan, {'nombre': 'Otro nombre', 'precio': 1000}, 'bodega')
        self.catan.refresh_from_db()
        self.assertEqual(self.catan.nombre, 'Catan')
        self.assertEqual(self.catan.precio, 1000)

    def test_valores_invalidos_dan_400(self):
        self.assertEqual(self.patch(self.catan, {'stock': -1}, 'bodega').status_code, 400)
        self.assertEqual(self.patch(self.catan, {'precio': 'abc'}, 'bodega').status_code, 400)

    def test_cuenta_sin_staff_recibe_403(self):
        self.assertEqual(self.patch(self.catan, {'precio': 1}, 'cliente1').status_code, 403)
        self.catan.refresh_from_db()
        self.assertEqual(self.catan.precio, 24990)

    def test_sin_token_recibe_401(self):
        self.assertEqual(self.patch(self.catan, {'precio': 1}).status_code, 401)

    def test_staff_ve_tambien_los_juegos_no_disponibles(self):
        h = self.cabecera('bodega')
        nombres = [j['nombre'] for j in self.client.get('/api/juegos/', **h).json()]
        self.assertEqual(nombres, ['Catan', 'Risk', 'Dixit'])
        self.assertEqual(self.client.get(f'/api/juegos/{self.dixit.pk}/', **h).status_code, 200)
        r = self.patch(self.dixit, {'disponible': True}, 'bodega')
        self.assertEqual(r.status_code, 200)

    def test_publico_y_cuentas_sin_staff_no_ven_los_no_disponibles(self):
        for extra in ({}, self.cabecera('cliente1')):
            nombres = [j['nombre'] for j in self.client.get('/api/juegos/', **extra).json()]
            self.assertEqual(nombres, ['Catan', 'Risk'])
            self.assertEqual(
                self.client.get(f'/api/juegos/{self.dixit.pk}/', **extra).status_code, 404)

    def test_un_juego_dejado_no_disponible_sale_del_publico(self):
        self.patch(self.catan, {'disponible': False}, 'bodega')
        nombres = [j['nombre'] for j in self.client.get('/api/juegos/').json()]
        self.assertEqual(nombres, ['Risk'])

    def test_eliminar_responde_405_en_todas_las_rutas(self):
        for usuario in ('bodega', 'cliente1'):
            h = self.cabecera(usuario)
            for url in ('/api/juegos/', f'/api/juegos/{self.catan.pk}/', '/api/categorias/',
                        f'/api/categorias/{self.catan.categoria_id}/', '/api/pedidos/'):
                self.assertEqual(self.client.delete(url, **h).status_code, 405, (usuario, url))
        self.assertTrue(Juego.objects.filter(pk=self.catan.pk).exists())

    def test_no_se_crean_ni_reemplazan_juegos_por_la_api(self):
        h = self.cabecera('bodega')
        r = self.client.post('/api/juegos/', {'nombre': 'Nuevo', 'precio': 1}, **h)
        self.assertEqual(r.status_code, 405)
        r = self.client.put(f'/api/juegos/{self.catan.pk}/', {'precio': 1},
                            content_type='application/json', **h)
        self.assertEqual(r.status_code, 405)


class ApiCasosLimiteTests(TestCase):
    def setUp(self):
        cat = Categoria.objects.create(nombre='Estrategia')
        self.catan = Juego.objects.create(categoria=cat, nombre='Catan', precio=24990, stock=10)
        User.objects.create_user('sincorreo', '', 'Inacap.2026')

    def cabecera(self, usuario):
        r = self.client.post('/api/token/', {'username': usuario, 'password': 'Inacap.2026'})
        return {'HTTP_AUTHORIZATION': f"Bearer {r.json()['access']}"}

    def test_categoria_demasiado_grande_o_rara_no_da_error(self):
        for valor in ('99999999999999999999', 'abc', '-1'):
            r = self.client.get('/api/juegos/?categoria=' + valor)
            self.assertEqual(r.status_code, 200, valor)
            self.assertEqual(r.json(), [], valor)

    def test_cuenta_sin_correo_no_puede_crear_pedidos(self):
        r = self.client.post('/api/pedidos/', {'juego': self.catan.pk, 'telefono': '1', 'cantidad': 1},
                             **self.cabecera('sincorreo'))
        self.assertEqual(r.status_code, 400)
        self.assertIn('no tiene un correo registrado', str(r.json()))
        self.assertEqual(Pedido.objects.count(), 0)
