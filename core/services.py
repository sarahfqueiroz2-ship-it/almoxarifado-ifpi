from django.db import transaction
from django.utils import timezone
from .models import Material, Pedido, Movimentacao, Entrada


class SaldoInsuficiente(Exception):
    pass


@transaction.atomic
def registrar_entrada(material: Material, quantidade: int, responsavel):
    material.refresh_from_db()
    material.saldo += quantidade
    material.save(update_fields=["saldo"])
    Entrada.objects.create(material=material, quantidade=quantidade, responsavel=responsavel)
    Movimentacao.objects.create(
        tipo="entrada", material=material, quantidade=quantidade, responsavel=responsavel
    )


@transaction.atomic
def atender_pedido(pedido: Pedido, gerente):
    # trava a linha para evitar dupla baixa concorrente
    pedido = Pedido.objects.select_for_update().get(pk=pedido.pk)
    if pedido.status != "pendente":
        raise ValueError("Pedido já foi decidido.")

    material = Material.objects.select_for_update().get(pk=pedido.material_id)
    if pedido.quantidade > material.saldo:
        raise SaldoInsuficiente(
            f"Saldo insuficiente: disponível {material.saldo}, solicitado {pedido.quantidade}. "
            "O pedido permanece pendente."
        )

    material.saldo -= pedido.quantidade
    material.save(update_fields=["saldo"])

    pedido.status = "atendido"
    pedido.decidido_por = gerente
    pedido.decidido_em = timezone.now()
    pedido.save(update_fields=["status", "decidido_por", "decidido_em"])

    Movimentacao.objects.create(
        tipo="saida", material=material, quantidade=pedido.quantidade,
        responsavel=gerente, pedido=pedido,
    )


@transaction.atomic
def recusar_pedido(pedido: Pedido, gerente, motivo: str):
    pedido = Pedido.objects.select_for_update().get(pk=pedido.pk)
    if pedido.status != "pendente":
        raise ValueError("Pedido já foi decidido.")
    if not motivo.strip():
        raise ValueError("Motivo da recusa é obrigatório.")
    pedido.status = "recusado"
    pedido.decidido_por = gerente
    pedido.decidido_em = timezone.now()
    pedido.motivo_recusa = motivo.strip()
    pedido.save(update_fields=["status", "decidido_por", "decidido_em", "motivo_recusa"])