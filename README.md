# Tienda de juegos de mesa

Proyecto Django (TI3041 Programación Back End, Taller final).
Catálogo de juegos de mesa con panel de administración, cuentas de usuario y pedidos.

**Integrantes:** Eric Torrejón y Sebastián Ortega

**URL pública:** https://nnnagato.pythonanywhere.com (panel de administración en https://nnnagato.pythonanywhere.com/admin/)

## Cómo ejecutar en local

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

El repositorio incluye la base de datos SQLite de desarrollo (`db.sqlite3`) con los datos y usuarios de prueba, y las imágenes en `media/`. Para recrear los usuarios y el grupo en una base nueva:

```powershell
python manage.py loaddata datos_usuarios.json
```

Para ejecutar las pruebas: `python manage.py test`

### Variables de entorno

En local no se necesita ninguna. En el servidor se definen así:

| Variable | Uso | Ejemplo |
|---|---|---|
| `DEBUG` | Modo depuración. Si no existe, vale `True`. En el servidor debe ser `False`. | `False` |
| `SECRET_KEY` | Clave secreta de Django. Es obligatoria cuando `DEBUG` es `False`. | _(valor secreto, no se sube al repositorio)_ |
| `ALLOWED_HOSTS` | Dominios permitidos, separados por coma. Siempre se permiten `localhost` y `127.0.0.1`. | `mitienda.example.com` |
| `CSRF_TRUSTED_ORIGINS` | Orígenes de confianza para los formularios, con `https://`. | `https://mitienda.example.com` |

## Usuarios de prueba

| Usuario | Contraseña | Grupo | Staff | Superusuario |
|---|---|---|---|---|
| admin | Inacap.2026 | Ninguno | Sí | Sí |
| bodega | Inacap.2026 | Bodega | Sí | No |
| cliente1 | Inacap.2026 | Ninguno | No | No |
| cliente2 | Inacap.2026 | Ninguno | No | No |

El grupo **Bodega** puede ver, agregar y modificar categorías y juegos, y solo ver pedidos.
`cliente1` y `cliente2` tienen pedidos de prueba.

## Rutas del sitio

| Ruta | Descripción | Requiere sesión |
|---|---|---|
| `/` | Catálogo con búsqueda y filtro por categoría | No |
| `/juego/<id>/` | Detalle del juego y formulario de pedido | Para pedir |
| `/cuentas/registro/` | Crear una cuenta | No |
| `/cuentas/entrar/` | Iniciar sesión | No |
| `/cuentas/salir/` | Cerrar sesión (envío por POST) | Sí |
| `/mis-pedidos/` | Pedidos de la cuenta, del más reciente al más antiguo | Sí |
| `/comprobante/<código>/` | Comprobante de un pedido propio (de otra cuenta responde 404) | Sí |
| `/admin/` | Panel de administración | Staff |
