#!/usr/bin/env bash
# Sai se houver erro
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate
python manage.py seed # Opcional: recarrega os dados fictícios no primeiro deploy