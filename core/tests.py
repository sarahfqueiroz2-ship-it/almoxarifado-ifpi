from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from .models import Setor, Perfil, Material, Pedido, Movimentacao
from .services import registrar_entrada, atender_pedido, recusar_pedido, SaldoInsuficiente


class DemonstracaoTests(TestCase):
    """Espelha o roteiro da demonstração obrigatória (6 passos)."""

    def setUp(self):
        self.ti = Setor.objects.create(nome="TI")
        self.adm = Setor.objects.create(nome="Administração")

        self.gerente = User.objects.create_user("gerente", password="g123")
        Perfil.objects.create(user=self.gerente, papel="gerencia", setor=self.adm)

        self.joao = User.objects.create_user("joao", password="s123")
        Perfil.objects.create(user=self.joao, papel="solicitante", setor=self.ti)

        self.maria = User.objects.create_user("maria", password="s123")
        Perfil.objects.create(user=self.maria, papel="solicitante", setor=self.adm)

        self.papel = Material.objects.create(
            codigo="PAP-A4", nome="Resma de papel A4",
            categoria="Papelaria", unidade="resma", saldo=0,
        )

    def _login(self, user):
        c = Client()
        c.force_login(user)
        return c

    # Passo 1
    def test_passo1_entrada_de_uma_unidade(self):
        registrar_entrada(self.papel, 1, self.gerente)
        self.papel.refresh_from_db()
        self.assertEqual(self.papel.saldo, 1)
        self.assertEqual(Movimentacao.objects.filter(tipo="entrada").count(), 1)

    # Passo 2
    def test_passo2_pedidos_mantem_saldo_e_isolamento(self):
        registrar_entrada(self.papel, 1, self.gerente)

        cj = self._login(self.joao)
        cm = self._login(self.maria)

        cj.post(reverse("novo_pedido"), {"material": self.papel.pk, "quantidade": 1, "justificativa": "Preciso"})
        cm.post(reverse("novo_pedido"), {"material": self.papel.pk, "quantidade": 1, "justificativa": "Também preciso"})

        self.papel.refresh_from_db()
        self.assertEqual(self.papel.saldo, 1, "Saldo não deve cair ao criar pedido pendente")
        self.assertEqual(Pedido.objects.count(), 2)

        # cada um vê apenas o próprio pedido
        resp_j = cj.get(reverse("meus_pedidos"))
        resp_m = cm.get(reverse("meus_pedidos"))
        self.assertContains(resp_j, "joao")
        self.assertNotContains(resp_j, "maria")
        self.assertContains(resp_m, "maria")
        self.assertNotContains(resp_m, "joao")

    # Passo 3
    def test_passo3_atendimento_registra_baixa_e_responsaveis(self):
        registrar_entrada(self.papel, 1, self.gerente)
        pedido_joao = Pedido.objects.create(
            solicitante=self.joao, setor=self.ti, material=self.papel,
            quantidade=1, justificativa="x",
        )
        atender_pedido(pedido_joao, self.gerente)
        self.papel.refresh_from_db()
        pedido_joao.refresh_from_db()
        self.assertEqual(self.papel.saldo, 0)
        self.assertEqual(pedido_joao.status, "atendido")
        self.assertEqual(pedido_joao.decidido_por, self.gerente)
        self.assertIsNotNone(pedido_joao.decidido_em)
        saida = Movimentacao.objects.get(tipo="saida")
        self.assertEqual(saida.responsavel, self.gerente)
        self.assertEqual(saida.pedido, pedido_joao)

    # Passo 4
    def test_passo4_saldo_insuficiente_mantem_pendente(self):
        registrar_entrada(self.papel, 1, self.gerente)
        p1 = Pedido.objects.create(solicitante=self.joao, setor=self.ti, material=self.papel, quantidade=1, justificativa="a")
        p2 = Pedido.objects.create(solicitante=self.maria, setor=self.adm, material=self.papel, quantidade=1, justificativa="b")
        atender_pedido(p1, self.gerente)

        with self.assertRaises(SaldoInsuficiente):
            atender_pedido(p2, self.gerente)

        self.papel.refresh_from_db()
        p2.refresh_from_db()
        self.assertEqual(self.papel.saldo, 0)
        self.assertEqual(p2.status, "pendente")
        self.assertEqual(Movimentacao.objects.filter(tipo="saida").count(), 1)

    # Passo 5
    def test_passo5_reposicao_e_atendimento_restante(self):
        registrar_entrada(self.papel, 1, self.gerente)
        p1 = Pedido.objects.create(solicitante=self.joao, setor=self.ti, material=self.papel, quantidade=1, justificativa="a")
        p2 = Pedido.objects.create(solicitante=self.maria, setor=self.adm, material=self.papel, quantidade=1, justificativa="b")
        atender_pedido(p1, self.gerente)
        try:
            atender_pedido(p2, self.gerente)
        except SaldoInsuficiente:
            pass

        registrar_entrada(self.papel, 1, self.gerente)
        atender_pedido(p2, self.gerente)
        self.papel.refresh_from_db()
        p2.refresh_from_db()
        self.assertEqual(self.papel.saldo, 0)
        self.assertEqual(p2.status, "atendido")
        self.assertEqual(Movimentacao.objects.filter(tipo="saida").count(), 2)

    # Passo 6
    def test_passo6_solicitante_nao_acessa_gerencia(self):
        c = self._login(self.joao)
        resp = c.get(reverse("gerencia_pedidos"))
        self.assertEqual(resp.status_code, 403)

        resp = c.post(reverse("entrada_nova"), {"material": self.papel.pk, "quantidade": 5})
        self.assertEqual(resp.status_code, 403)

    # Extra: baixa única
    def test_atendimento_nao_duplica_baixa(self):
        registrar_entrada(self.papel, 3, self.gerente)
        p = Pedido.objects.create(solicitante=self.joao, setor=self.ti, material=self.papel, quantidade=1, justificativa="x")
        atender_pedido(p, self.gerente)
        with self.assertRaises(ValueError):
            atender_pedido(p, self.gerente)
        self.papel.refresh_from_db()
        self.assertEqual(self.papel.saldo, 2)

    # Extra: recusa exige motivo
    def test_recusa_exige_motivo(self):
        p = Pedido.objects.create(solicitante=self.joao, setor=self.ti, material=self.papel, quantidade=1, justificativa="x")
        with self.assertRaises(ValueError):
            recusar_pedido(p, self.gerente, "   ")
        recusar_pedido(p, self.gerente, "Sem verba")
        p.refresh_from_db()
        self.assertEqual(p.status, "recusado")
        self.assertEqual(p.motivo_recusa, "Sem verba")