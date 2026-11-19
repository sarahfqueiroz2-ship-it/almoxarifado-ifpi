from django import forms
from django.contrib.auth.models import User
from .models import Material, Pedido, Perfil, Setor


class MaterialForm(forms.ModelForm):
    class Meta:
        model = Material
        fields = ["codigo", "nome", "categoria", "unidade"]
        widgets = {
            "codigo": forms.TextInput(attrs={"placeholder": "Ex.: PAP-A4"}),
            "nome": forms.TextInput(attrs={"placeholder": "Ex.: Resma de papel A4"}),
            "categoria": forms.TextInput(attrs={"placeholder": "Ex.: Papelaria"}),
            "unidade": forms.TextInput(attrs={"placeholder": "Ex.: resma, un, cx"}),
        }


class EntradaForm(forms.Form):
    material = forms.ModelChoiceField(queryset=Material.objects.all(), label="Material")
    quantidade = forms.IntegerField(min_value=1, label="Quantidade")
    observacao = forms.CharField(required=False, max_length=200, label="Observação")


class PedidoForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = ["material", "quantidade", "justificativa"]
        widgets = {
            "justificativa": forms.Textarea(attrs={"rows": 3, "placeholder": "Descreva a necessidade"}),
        }

    def clean_quantidade(self):
        q = self.cleaned_data["quantidade"]
        if q <= 0:
            raise forms.ValidationError("A quantidade deve ser positiva.")
        return q


class SolicitanteForm(forms.Form):
    nome = forms.CharField(max_length=150, label="Nome completo")
    username = forms.CharField(max_length=150, label="Usuário")
    setor = forms.ModelChoiceField(queryset=Setor.objects.all(), label="Setor de lotação")
    senha = forms.CharField(widget=forms.PasswordInput, label="Senha inicial", min_length=6)

    def clean_username(self):
        u = self.cleaned_data["username"]
        if User.objects.filter(username=u).exists():
            raise forms.ValidationError("Já existe um usuário com esse nome.")
        return u

    def save(self):
        user = User.objects.create_user(
            username=self.cleaned_data["username"],
            password=self.cleaned_data["senha"],
            first_name=self.cleaned_data["nome"],
        )
        Perfil.objects.create(user=user, papel="solicitante", setor=self.cleaned_data["setor"])
        return user