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

## API REST

La API devuelve JSON. En los ejemplos se usa la URL publicada; para probar en local se reemplaza por `http://127.0.0.1:8000`.
Los ejemplos usan `curl` (en PowerShell se escribe `curl.exe`) y también se pueden reproducir en Thunder Client.

### Rutas

| Método | Ruta | ¿Exige token? | Qué hace |
|---|---|---|---|
| GET | `/api/categorias/` | No | Lista las categorías |
| GET | `/api/juegos/` | No | Lista los juegos disponibles. Admite `?categoria=<id>` y `?buscar=<texto>`, combinables |
| GET | `/api/juegos/<id>/` | No | Detalle de un juego disponible (404 si no existe o no está disponible) |
| POST | `/api/token/` | No | Entrega el token de acceso (`access`, dura 30 minutos) y el de renovación (`refresh`) a partir de `username` y `password` |
| POST | `/api/token/refresh/` | No (envía el `refresh`) | Entrega un nuevo token de acceso |
| GET | `/api/pedidos/` | Sí | Lista solo los pedidos de la cuenta del token |
| GET | `/api/pedidos/<id>/` | Sí | Detalle de un pedido propio (uno ajeno responde 404) |
| POST | `/api/pedidos/` | Sí | Crea un pedido a nombre de la cuenta del token con `juego`, `telefono` y `cantidad` |
| PATCH | `/api/juegos/<id>/` | Sí, solo staff | Modifica `precio`, `stock` o `disponible` de un juego |

Ninguna ruta permite eliminar: `DELETE` responde 405. Los pedidos no se modifican por la API, y los juegos no se crean ni se reemplazan.
El staff con token ve también los juegos no disponibles en `/api/juegos/`; el público solo ve los disponibles.

### Ejemplos

API pública (sin token):

```bash
curl https://nnnagato.pythonanywhere.com/api/categorias/
curl https://nnnagato.pythonanywhere.com/api/juegos/
curl "https://nnnagato.pythonanywhere.com/api/juegos/?categoria=2&buscar=catan"
curl https://nnnagato.pythonanywhere.com/api/juegos/2/
```

Obtener los tokens (usuarios de prueba) y renovar el de acceso:

```bash
curl -X POST https://nnnagato.pythonanywhere.com/api/token/ -d "username=cliente1&password=Inacap.2026"
# Respuesta: {"refresh": "<token de renovación>", "access": "<token de acceso>"}

curl -X POST https://nnnagato.pythonanywhere.com/api/token/refresh/ -d "refresh=<token de renovación>"
```

API privada: el token de acceso se envía en la cabecera `Authorization`:

```bash
curl -H "Authorization: Bearer <token de acceso>" https://nnnagato.pythonanywhere.com/api/pedidos/
curl -H "Authorization: Bearer <token de acceso>" https://nnnagato.pythonanywhere.com/api/pedidos/3/

curl -X POST https://nnnagato.pythonanywhere.com/api/pedidos/ \
  -H "Authorization: Bearer <token de acceso>" \
  -d "juego=2&telefono=+56911112222&cantidad=1"
```

Modificar un juego (solo staff, por ejemplo con el usuario `bodega`):

```bash
curl -X PATCH https://nnnagato.pythonanywhere.com/api/juegos/2/ \
  -H "Authorization: Bearer <token de acceso del staff>" \
  -d "stock=15&precio=24990"
```

### Códigos de respuesta

| Código | Cuándo ocurre |
|---|---|
| 200 / 201 | Consulta o modificación correcta / pedido creado |
| 400 | Datos inválidos al crear un pedido: cantidad fuera de 1 a 5, cantidad mayor al stock, juego agotado o no disponible, o faltan datos. La respuesta explica el error |
| 401 | Falta el token, es inválido o está vencido, o las credenciales de `/api/token/` son incorrectas |
| 403 | La cuenta no es staff e intenta modificar un juego |
| 404 | El juego no existe o no está disponible, o el pedido no es de la cuenta del token |
| 405 | Método no permitido, por ejemplo eliminar |
