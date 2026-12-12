from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class RegistroTests(TestCase):
    datos = {
        'username': 'ana', 'first_name': 'Ana', 'email': 'ana@correo.cl',
        'password1': 'Inacap.2026', 'password2': 'Inacap.2026',
    }

    def test_registro_crea_cuenta(self):
        r = self.client.post(reverse('cuentas:registro'), self.datos)
        self.assertEqual(r.status_code, 302)
        self.assertTrue(User.objects.filter(username='ana').exists())

    def test_correo_no_se_puede_repetir(self):
        User.objects.create_user('otra', 'ANA@correo.cl', 'Inacap.2026')
        r = self.client.post(reverse('cuentas:registro'), self.datos)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username='ana').exists())

    def test_correo_obligatorio(self):
        r = self.client.post(reverse('cuentas:registro'), {**self.datos, 'email': ''})
        self.assertFalse(User.objects.filter(username='ana').exists())

    def test_contrasenas_distintas(self):
        r = self.client.post(reverse('cuentas:registro'), {**self.datos, 'password2': 'Otra.2026x'})
        self.assertFalse(User.objects.filter(username='ana').exists())

    def test_contrasena_debil_rechazada(self):
        r = self.client.post(reverse('cuentas:registro'),
                             {**self.datos, 'password1': '12345678', 'password2': '12345678'})
        self.assertFalse(User.objects.filter(username='ana').exists())


class SesionTests(TestCase):
    def setUp(self):
        User.objects.create_user('ana', 'ana@correo.cl', 'Inacap.2026', first_name='Ana')

    def test_menu_sin_sesion(self):
        r = self.client.get(reverse('catalogo:lista_juegos'))
        self.assertContains(r, 'Entrar')
        self.assertContains(r, 'Registrarse')
        self.assertNotContains(r, 'Salir')

    def test_login_y_menu_con_sesion(self):
        r = self.client.post(reverse('cuentas:login'),
                             {'username': 'ana', 'password': 'Inacap.2026'})
        self.assertRedirects(r, reverse('catalogo:lista_juegos'))
        r = self.client.get(reverse('catalogo:lista_juegos'))
        self.assertContains(r, 'Hola, Ana')
        self.assertContains(r, 'Salir')
        self.assertNotContains(r, 'Registrarse')

    def test_logout(self):
        self.client.login(username='ana', password='Inacap.2026')
        self.client.post(reverse('cuentas:logout'))
        r = self.client.get(reverse('catalogo:lista_juegos'))
        self.assertContains(r, 'Entrar')

    def test_login_respeta_next(self):
        r = self.client.post(reverse('cuentas:login') + '?next=/juego/1/',
                             {'username': 'ana', 'password': 'Inacap.2026', 'next': '/juego/1/'})
        self.assertRedirects(r, '/juego/1/', fetch_redirect_response=False)
