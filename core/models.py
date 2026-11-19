from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator


class Setor(models.Model):
    nome = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.nome


class Perfil(models.Model):
    """Complementa o User com setor de lotação e papel."""
    PAPEIS = (("gerencia", "Gerência"), ("solicitante", "Solicitante"))
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="perfil")
    setor = models.ForeignKey(Setor, on_delete=models.PROTECT, null=True, blank=True)
    papel = models.CharField(max_length=20, choices=PAPEIS, default="solicitante")

    def __str__(self):
        return f"{self.user.username} ({self.papel})"


class Material(models.Model):
    codigo = models.CharField(max_length=30, unique=True)
    nome = models.CharField(max_length=120)
    categoria = models.CharField(max_length=80)
    unidade = models.CharField(max_length=20, help_text="Ex.: un, cx, resma")
    saldo = models.IntegerField(default=0, validators=[MinValueValidator(0)])

    class Meta:
        ordering = ["nome"]

    @property
    def disponivel(self):
        return self.saldo > 0

    def __str__(self):
        return f"{self.codigo} — {self.nome}"


class Entrada(models.Model):
    """Registro de entrada de material (atualiza saldo)."""
    material = models.ForeignKey(Material, on_delete=models.PROTECT, related_name="entradas")
    quantidade = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    responsavel = models.ForeignKey(User, on_delete=models.PROTECT)
    criado_em = models.DateTimeField(auto_now_add=True)
    observacao = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-criado_em"]


class Pedido(models.Model):
    STATUS = (
        ("pendente", "Pendente"),
        ("atendido", "Atendido"),
        ("recusado", "Recusado"),
    )
    solicitante = models.ForeignKey(User, on_delete=models.PROTECT, related_name="pedidos")
    setor = models.ForeignKey(Setor, on_delete=models.PROTECT)
    material = models.ForeignKey(Material, on_delete=models.PROTECT, related_name="pedidos")
    quantidade = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    justificativa = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS, default="pendente")
    criado_em = models.DateTimeField(auto_now_add=True)
    decidido_por = models.ForeignKey(
        User, on_delete=models.PROTECT, null=True, blank=True, related_name="pedidos_decididos"
    )
    decidido_em = models.DateTimeField(null=True, blank=True)
    motivo_recusa = models.TextField(blank=True)

    class Meta:
        ordering = ["-criado_em"]


class Movimentacao(models.Model):
    """Histórico de saídas (baixa) e entradas, com responsável e data."""
    TIPOS = (("entrada", "Entrada"), ("saida", "Saída"))
    tipo = models.CharField(max_length=10, choices=TIPOS)
    material = models.ForeignKey(Material, on_delete=models.PROTECT, related_name="movimentacoes")
    quantidade = models.PositiveIntegerField()
    responsavel = models.ForeignKey(User, on_delete=models.PROTECT)
    pedido = models.ForeignKey(Pedido, on_delete=models.SET_NULL, null=True, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-criado_em"]