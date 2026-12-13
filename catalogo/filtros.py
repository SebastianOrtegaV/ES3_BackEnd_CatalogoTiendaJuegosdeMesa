LIMITE_ID = 2 ** 31


def filtrar_por_categoria(juegos, valor):
    """Filtra los juegos por el id de categoría recibido en la dirección.

    Si el valor no es un número válido (texto, negativo o demasiado grande),
    no coincide con ninguna categoría y el resultado queda vacío, en vez de
    provocar un error del servidor.
    """
    valor = (valor or '').strip()
    if not valor:
        return juegos
    if valor.isascii() and valor.isdigit() and int(valor) < LIMITE_ID:
        return juegos.filter(categoria_id=int(valor))
    return juegos.none()
