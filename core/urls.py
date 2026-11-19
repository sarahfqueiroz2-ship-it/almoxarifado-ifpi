from django.urls import path
from . import views

urlpatterns = [
    # rotas acessíveis a qualquer usuário autenticado
    path("", views.CatalogoView.as_view(), name="catalogo"),
    path("pedidos/novo/", views.CriarPedidoView.as_view(), name="novo_pedido"),
    path("pedidos/meus/", views.MeusPedidosView.as_view(), name="meus_pedidos"),

    # rotas restritas à gerência
    path("gerencia/pedidos/", views.gerencia_pedidos, name="gerencia_pedidos"),
    path("gerencia/pedidos/<int:pk>/atender/", views.atender, name="atender_pedido"),
    path("gerencia/pedidos/<int:pk>/recusar/", views.recusar, name="recusar_pedido"),
    path("gerencia/materiais/novo/", views.MaterialCreate.as_view(), name="material_novo"),
    path("gerencia/materiais/<int:pk>/editar/", views.MaterialUpdate.as_view(), name="material_editar"),
    path("gerencia/entradas/nova/", views.entrada_nova, name="entrada_nova"),
    path("gerencia/solicitantes/novo/", views.solicitante_novo, name="solicitante_novo"),
]