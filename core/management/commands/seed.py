from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from core.models import Setor, Perfil, Material
from core.services import registrar_entrada


class Command(BaseCommand):
    help = "Carrega dados fictícios para a demonstração."

    def handle(self, *args, **kwargs):
        setor_ti, _ = Setor.objects.get_or_create(nome="TI")
        setor_adm, _ = Setor.objects.get_or_create(nome="Administração")

        gerente, criado = User.objects.get_or_create(username="gerente")
        if criado:
            gerente.set_password("gerente123")
            gerente.save()
        Perfil.objects.get_or_create(user=gerente, defaults={"papel": "gerencia", "setor": setor_adm})

        for username, setor in [("joao", setor_ti), ("maria", setor_adm)]:
            u, criado = User.objects.get_or_create(username=username)
            if criado:
                u.set_password("senha123")
                u.save()
            Perfil.objects.get_or_create(user=u, defaults={"papel": "solicitante", "setor": setor})

        material, _ = Material.objects.get_or_create(
            codigo="PAP-A4", defaults={"nome": "Resma de papel A4", "categoria": "Papelaria",
                                       "unidade": "resma", "saldo": 0}
        )
        # entrada inicial de 1 unidade (passo 1 da demonstração)
        if material.entradas.count() == 0:
            registrar_entrada(material, 1, gerente)

        self.stdout.write(self.style.SUCCESS("Dados fictícios carregados."))