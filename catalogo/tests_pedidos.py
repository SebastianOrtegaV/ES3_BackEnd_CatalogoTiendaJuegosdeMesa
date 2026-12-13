from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Categoria, Juego, Pedido


class PedidoConCuentaTests(TestCase):
    def setUp(self):
        cat = Categoria.objects.create(nombre='Estrategia')
        self.juego = Juego.objects.create(categoria=cat, nombre='Catan', precio=24990, stock=10)
        self.user = User.objects.create_user(
            'ana', 'ana@correo.cl', 'Inacap.2026', first_name='Ana', last_name='Soto')
        self.url = reverse('catalogo:detalle_juego', args=[self.juego.pk])

    def test_detalle_se_ve_sin_sesion(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'iniciar sesión')

    def test_pedir_sin_sesion_lleva_al_login_y_no_guarda(self):
        r = self.client.post(self.url, {'telefono': '+56911112222', 'cantidad': 1})
        self.assertRedirects(r, f"{reverse('cuentas:login')}?next={self.url}",
                             fetch_redirect_response=False)
        self.assertEqual(Pedido.objects.count(), 0)

    def test_pedido_queda_asociado_a_la_cuenta(self):
        self.client.login(username='ana', password='Inacap.2026')
        r = self.client.post(self.url, {'telefono': '+56911112222', 'cantidad': 2})
        pedido = Pedido.objects.get()
        self.assertRedirects(r, reverse('catalogo:comprobante', args=[pedido.codigo]))
        self.assertEqual(pedido.usuario, self.user)
        self.assertEqual(pedido.nombre, 'Ana Soto')
        self.assertEqual(pedido.email, 'ana@correo.cl')
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, 8)

    def test_formulario_solo_pide_telefono_y_cantidad(self):
        self.client.login(username='ana', password='Inacap.2026')
        r = self.client.get(self.url)
        self.assertEqual(list(r.context['form'].fields), ['telefono', 'cantidad'])

    def test_se_mantienen_validaciones_de_cantidad_y_stock(self):
        self.client.login(username='ana', password='Inacap.2026')
        for cantidad in (0, 6):
            self.client.post(self.url, {'telefono': '1', 'cantidad': cantidad})
        self.juego.stock = 2
        self.juego.save()
        self.client.post(self.url, {'telefono': '1', 'cantidad': 3})
        self.assertEqual(Pedido.objects.count(), 0)


class MisPedidosTests(TestCase):
    def setUp(self):
        cat = Categoria.objects.create(nombre='Estrategia')
        self.juego = Juego.objects.create(categoria=cat, nombre='Catan', precio=24990, stock=10)
        self.ana = User.objects.create_user('ana', 'ana@correo.cl', 'Inacap.2026')
        self.beto = User.objects.create_user('beto', 'beto@correo.cl', 'Inacap.2026')
        self.p_ana = Pedido.objects.create(juego=self.juego, usuario=self.ana, nombre='ana',
                                           email='ana@correo.cl', telefono='1', cantidad=1)
        self.p_ana2 = Pedido.objects.create(juego=self.juego, usuario=self.ana, nombre='ana',
                                            email='ana@correo.cl', telefono='1', cantidad=2)
        self.p_beto = Pedido.objects.create(juego=self.juego, usuario=self.beto, nombre='beto',
                                            email='beto@correo.cl', telefono='1', cantidad=3)

    def test_mis_pedidos_exige_sesion(self):
        r = self.client.get(reverse('catalogo:mis_pedidos'))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse('cuentas:login'), r['Location'])

    def test_mis_pedidos_solo_muestra_los_propios_del_mas_reciente_al_mas_antiguo(self):
        self.client.login(username='ana', password='Inacap.2026')
        r = self.client.get(reverse('catalogo:mis_pedidos'))
        self.assertEqual(list(r.context['pedidos']), [self.p_ana2, self.p_ana])
        self.assertNotContains(r, self.p_beto.codigo)
        self.assertContains(r, '$49.980')

    def test_comprobante_propio(self):
        self.client.login(username='ana', password='Inacap.2026')
        r = self.client.get(reverse('catalogo:comprobante', args=[self.p_ana.codigo]))
        self.assertEqual(r.status_code, 200)

    def test_comprobante_ajeno_da_404(self):
        self.client.login(username='ana', password='Inacap.2026')
        r = self.client.get(reverse('catalogo:comprobante', args=[self.p_beto.codigo]))
        self.assertEqual(r.status_code, 404)

    def test_comprobante_sin_sesion_va_al_login(self):
        r = self.client.get(reverse('catalogo:comprobante', args=[self.p_ana.codigo]))
        self.assertEqual(r.status_code, 302)


class PanelPedidosTests(TestCase):
    def test_listado_del_panel_muestra_la_cuenta(self):
        cat = Categoria.objects.create(nombre='Estrategia')
        juego = Juego.objects.create(categoria=cat, nombre='Catan', precio=24990, stock=10)
        ana = User.objects.create_user('ana', 'ana@correo.cl', 'Inacap.2026')
        Pedido.objects.create(juego=juego, usuario=ana, nombre='Ana', email='ana@correo.cl',
                              telefono='1', cantidad=1)
        User.objects.create_superuser('root', 'root@correo.cl', 'Inacap.2026')
        self.client.login(username='root', password='Inacap.2026')
        r = self.client.get(reverse('admin:catalogo_pedido_changelist'))
        self.assertContains(r, 'Cuenta')
        self.assertContains(r, 'ana')


class FiltroCategoriaSeguroTests(TestCase):
    def setUp(self):
        cat = Categoria.objects.create(nombre='Estrategia')
        Juego.objects.create(categoria=cat, nombre='Catan', precio=24990, stock=10)
        self.cat = cat

    def test_valores_raros_no_provocan_error_y_no_muestran_juegos(self):
        for valor in ('abc', '-1', '99999999999999999999', '1.5', '%C2%B2', '%00'):
            r = self.client.get('/?categoria=' + valor)
            self.assertEqual(r.status_code, 200, valor)
            self.assertEqual(list(r.context['juegos']), [], valor)

    def test_categoria_valida_y_vacia_siguen_funcionando(self):
        self.assertEqual(len(self.client.get(f'/?categoria={self.cat.pk}').context['juegos']), 1)
        self.assertEqual(len(self.client.get('/?categoria=').context['juegos']), 1)


class CuentaSinCorreoTests(TestCase):
    def setUp(self):
        cat = Categoria.objects.create(nombre='Estrategia')
        self.juego = Juego.objects.create(categoria=cat, nombre='Catan', precio=24990, stock=10)
        User.objects.create_user('sincorreo', '', 'Inacap.2026')

    def test_sitio_no_guarda_pedido_si_la_cuenta_no_tiene_correo(self):
        self.client.login(username='sincorreo', password='Inacap.2026')
        r = self.client.post(reverse('catalogo:detalle_juego', args=[self.juego.pk]),
                             {'telefono': '+56911112222', 'cantidad': 1})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'no tiene un correo registrado')
        self.assertEqual(Pedido.objects.count(), 0)
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, 10)
