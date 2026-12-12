from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from .models import Juego, Categoria, Pedido
from .forms import PedidoForm

def lista_juegos(request):
    categoria_id = request.GET.get('categoria')
    busqueda = request.GET.get('q', '')

    juegos = Juego.objects.select_related('categoria').filter(disponible=True)

    if categoria_id:
        juegos = juegos.filter(categoria_id=categoria_id)
    if busqueda:
        juegos = juegos.filter(nombre__icontains=busqueda)

    context = {
        'juegos': juegos,
        'categorias': Categoria.objects.all(),
        'busqueda_actual': busqueda,
        'categoria_actual': categoria_id,
    }
    return render(request, 'catalogo/index.html', context)

def detalle_juego(request, pk):
    juego = get_object_or_404(
        Juego.objects.select_related('categoria'),
        pk=pk, disponible=True
    )

    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        form = PedidoForm(request.POST, juego=juego)
        if form.is_valid():
            pedido = form.save(commit=False)
            pedido.juego = juego
            pedido.usuario = request.user
            pedido.nombre = request.user.get_full_name() or request.user.username
            pedido.email = request.user.email
            pedido.save()
            juego.stock -= pedido.cantidad
            juego.save()
            # Redirige al comprobante usando el código único del pedido (Paso 12.2)
            return redirect('catalogo:comprobante', codigo=pedido.codigo)
    else:
        form = PedidoForm(juego=juego)

    return render(request, 'catalogo/detalle.html', {'juego': juego, 'form': form})

def comprobante(request, codigo):
    pedido = get_object_or_404(Pedido.objects.select_related('juego'), codigo=codigo)
    return render(request, 'catalogo/comprobante.html', {'pedido': pedido})