"""Revisión posterior a las dos ejecuciones principales. Comprueba una ficha ya editada."""
import csv
import io
import json

import pytest
from django.urls import reverse
from tests.fixtures import client
from test_flujos import MODS, preparar


@pytest.mark.django_db
@pytest.mark.parametrize("modulo", MODS)
def test_estado_en_tres_vistas(client, modulo):
    proyecto, inicial, final, titulo, obj, url = preparar(client, modulo)
    cambio = client.json.patch(url, json.dumps({"version": obj["version"], "status": final.pk}))
    assert cambio.status_code == 200
    lectura = client.get(url)
    filtros = client.get(reverse(modulo+"-filters-data"), {"project": proyecto.pk})
    salida = client.get(reverse(modulo+"-csv"), {"uuid": getattr(proyecto, modulo+"_csv_uuid")})
    assert lectura.status_code == filtros.status_code == salida.status_code == 200
    assert lectura.data["status"] == final.pk and lectura.data["subject"] == titulo
    por_estado = {s["id"]: s["count"] for s in filtros.data["statuses"]}
    assert por_estado[inicial.pk] == 0 and por_estado[final.pk] == 1
    filas = list(csv.DictReader(io.StringIO(salida.content.decode("utf-8-sig"))))
    assert len(filas) == 1 and int(filas[0]["id"]) == obj["id"]
    assert filas[0]["status"] == final.name and filas[0]["subject"] == titulo
