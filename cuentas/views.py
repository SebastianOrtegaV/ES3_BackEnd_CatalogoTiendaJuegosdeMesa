from django.contrib import messages
from django.shortcuts import render, redirect

from .forms import RegistroForm


def registro(request):
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Cuenta creada. Ya puedes iniciar sesión.')
            return redirect('catalogo:lista_juegos')
    else:
        form = RegistroForm()
    return render(request, 'cuentas/registro.html', {'form': form})
