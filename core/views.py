from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.views.generic import ListView, CreateView, UpdateView
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.db.models import Q
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator

from .models import Material, Pedido
from .forms import PedidoForm, MaterialForm, EntradaForm, SolicitanteForm
from .permissions import gerencia_required
from .services import (
    atender_pedido, recusar_pedido, registrar_entrada, SaldoInsuficiente,
)


# ============================================================
# Views acessíveis a qualquer usuário autenticado
# ============================================================

class CatalogoView(LoginRequiredMixin, ListView):
    model = Material
    template_name = "catalogo.html"
    context_object_name = "materiais"

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(Q(nome__icontains=q) | Q(codigo__icontains=q))
        return qs


class CriarPedidoView(LoginRequiredMixin, CreateView):
    model = Pedido
    form_class = PedidoForm
    template_name = "pedido_form.html"
    success_url = reverse_lazy("meus_pedidos")

    def get_initial(self):
        initial = super().get_initial()
        material_id = self.request.GET.get("material")
        if material_id:
            initial["material"] = material_id
        return initial

    def form_valid(self, form):
        pedido = form.save(commit=False)
        pedido.solicitante = self.request.user
        pedido.setor = self.request.user.perfil.setor
        pedido.save()
        messages.success(self.request, "Pedido enviado. Aguarde análise da gerência.")
        return redirect(self.success_url)


class MeusPedidosView(LoginRequiredMixin, ListView):
    template_name = "meus_pedidos.html"
    context_object_name = "pedidos"

    def get_queryset(self):
        # solicitante vê APENAS os próprios pedidos
        return Pedido.objects.filter(solicitante=self.request.user)


# ============================================================
# Views restritas à gerência
# ============================================================

@gerencia_required
def gerencia_pedidos(request):
    pendentes = (
        Pedido.objects.filter(status="pendente")
        .select_related("material", "solicitante", "setor")
    )
    return render(request, "gerencia_pedidos.html", {"pendentes": pendentes})


@gerencia_required
def atender(request, pk):
    pedido = get_object_or_404(Pedido, pk=pk)
    try:
        atender_pedido(pedido, request.user)
        messages.success(request, "Pedido atendido e baixa registrada.")
    except SaldoInsuficiente as e:
        messages.error(request, str(e))
    except ValueError as e:
        messages.error(request, str(e))
    return redirect("gerencia_pedidos")


@gerencia_required
def recusar(request, pk):
    pedido = get_object_or_404(Pedido, pk=pk)
    motivo = request.POST.get("motivo", "")
    try:
        recusar_pedido(pedido, request.user, motivo)
        messages.warning(request, "Pedido recusado.")
    except ValueError as e:
        messages.error(request, str(e))
    return redirect("gerencia_pedidos")


@method_decorator(gerencia_required, name="dispatch")
class MaterialCreate(LoginRequiredMixin, CreateView):
    model = Material
    form_class = MaterialForm
    template_name = "material_form.html"
    success_url = reverse_lazy("catalogo")

    def form_valid(self, form):
        messages.success(self.request, "Material cadastrado.")
        return super().form_valid(form)


@method_decorator(gerencia_required, name="dispatch")
class MaterialUpdate(LoginRequiredMixin, UpdateView):
    model = Material
    form_class = MaterialForm
    template_name = "material_form.html"
    success_url = reverse_lazy("catalogo")

    def form_valid(self, form):
        messages.success(self.request, "Material atualizado.")
        return super().form_valid(form)


@gerencia_required
def entrada_nova(request):
    form = EntradaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        registrar_entrada(
            form.cleaned_data["material"],
            form.cleaned_data["quantidade"],
            request.user,
        )
        messages.success(request, "Entrada registrada e saldo atualizado.")
        return redirect("catalogo")
    return render(request, "entrada_form.html", {"form": form})


@gerencia_required
def solicitante_novo(request):
    form = SolicitanteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        u = form.save()
        messages.success(request, f"Solicitante {u.username} cadastrado.")
        return redirect("catalogo")
    return render(request, "solicitante_form.html", {"form": form})