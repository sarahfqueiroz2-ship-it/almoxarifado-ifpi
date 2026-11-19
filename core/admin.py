from django.contrib import admin
from .models import Setor, Perfil, Material, Entrada, Pedido, Movimentacao

@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nome", "categoria", "unidade", "saldo")
    search_fields = ("codigo", "nome")

admin.site.register([Setor, Perfil, Entrada, Pedido, Movimentacao])