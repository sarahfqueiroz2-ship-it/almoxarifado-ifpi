# Sistema de Almoxarifado — IFPI Campus Pedro II

Sistema web em **Python + Django + SQLite** para controle de estoque, pedidos e entregas do almoxarifado.

## Integrantes
- Nome 1 — matrícula
- Nome 2 — matrícula
- Nome 3 — matrícula
- Nome 4 — matrícula

## Tecnologias
- Python 3.10+
- Django 5.x
- SQLite (padrão)
- Django ORM

## Instalação

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed            # carrega dados fictícios
python manage.py runserver