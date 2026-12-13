from rest_framework.permissions import SAFE_METHODS, BasePermission


class SoloStaffModifica(BasePermission):
    """Cualquiera puede leer; solo el staff puede modificar (PATCH).

    - Sin token en una escritura: 401 (lo responde la autenticación JWT).
    - Con token pero sin ser staff en un PATCH: 403.
    - Cualquier otro método de escritura (POST, PUT, DELETE) pasa este permiso
      y la vista responde 405, porque la API no permite crear ni eliminar juegos.
    """

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method == 'PATCH':
            return request.user.is_staff
        return True
