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
