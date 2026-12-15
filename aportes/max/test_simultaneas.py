"""Dos personas editan el mismo elemento a la vez. Datos sintéticos, sin cambiar Taiga.

distintos  A cambia el asunto y B la descripción. Taiga acepta estas ediciones cuando llegan
           una tras otra, así que al final deben conservarse los dos cambios.
mismo      Las dos cambian el asunto desde la versión 1. Solo una debe aceptarse.
"""
import csv
import json
import os
import threading
from pathlib import Path

import pytest
from django.db import connections
from django.urls import reverse
from tests import factories as f
from tests.fixtures import client  # fixture original de Taiga
from test_flujos import preparar

from taiga.projects.issues.api import IssueViewSet
from taiga.projects.tasks.api import TaskViewSet
from taiga.projects.userstories.api import UserStoryViewSet

VISTAS = {"tasks": TaskViewSet, "issues": IssueViewSet, "userstories": UserStoryViewSet}
REPETICIONES = int(os.environ.get("CAS_REPETICIONES", "30"))
SALIDA = Path(os.environ["CAS_OUT"])
VARIANTE = os.environ["CAS_VARIANTE"]
ESPERA = 30


def enviar(cliente, url, cuerpo, inicio, respuestas, quien):
    try:
        if inicio:
            inicio.wait(ESPERA)
        r = cliente.json.patch(url, json.dumps(cuerpo))
        respuestas[quien] = r.status_code
    except Exception as e:  # queda registrado y hace fallar la prueba
        respuestas[quien] = repr(e)
    finally:
        if inicio:
            connections.close_all()


def forzar_lectura_previa(monkeypatch, vista):
    """Las dos peticiones cargan su copia antes de que cualquiera guarde."""
    original = vista.get_object_or_none
    barrera = threading.Barrier(2)
    local = threading.local()

    def leer(self, *args, **kwargs):
        obj = original(self, *args, **kwargs)
        if not getattr(local, "listo", False):
            local.listo = True
            barrera.wait(ESPERA)
        return obj

    monkeypatch.setattr(vista, "get_object_or_none", leer)


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("modulo", VISTAS)
@pytest.mark.parametrize("campos", ["distintos", "mismo"])
@pytest.mark.parametrize("modo", ["secuencial", "simultaneo", "forzado"])
def test_dos_ediciones(client, monkeypatch, modo, campos, modulo):
    proyecto, _, _, titulo, _, _ = preparar(client, modulo)
    otra = f.UserFactory.create()
    f.MembershipFactory.create(project=proyecto, user=otra, is_admin=True)
    cliente_b = type(client)()
    cliente_b.login(otra)
    filas = []
    for n in range(1, REPETICIONES + 1):
        alta = client.json.post(reverse(modulo + "-list"), json.dumps(
            {"project": proyecto.pk, "subject": titulo, "description": "inicial"}))
        assert alta.status_code == 201, alta.data
        url = reverse(modulo + "-detail", kwargs={"pk": alta.data["id"]})
        version = alta.data["version"]
        a = {"version": version, "subject": "cambio de A"}
        b = {"version": version, **({"description": "cambio de B"} if campos == "distintos"
                                    else {"subject": "cambio de B"})}
        respuestas = {}
        if modo == "secuencial":
            enviar(client, url, a, None, respuestas, "A")
            enviar(cliente_b, url, b, None, respuestas, "B")
        else:
            with monkeypatch.context() as m:
                if modo == "forzado":
                    forzar_lectura_previa(m, VISTAS[modulo])
                inicio = threading.Barrier(2)
                hilos = [threading.Thread(target=enviar, args=(c, url, d, inicio, respuestas, q))
                         for c, d, q in ((client, a, "A"), (cliente_b, b, "B"))]
                for h in hilos:
                    h.start()
                for h in hilos:
                    h.join(2 * ESPERA)
        final = client.get(url).data
        asunto, descripcion = final["subject"], final["description"]
        conserva_a = asunto == "cambio de A"
        conserva_b = (descripcion if campos == "distintos" else asunto) == "cambio de B"
        # Cambio perdido: la API respondió 200 y el dato aceptado ya no está.
        perdidos = int(respuestas["A"] == 200 and not conserva_a) + int(respuestas["B"] == 200 and not conserva_b)
        filas.append([VARIANTE, modo, campos, modulo, n, respuestas["A"], respuestas["B"],
                      asunto, descripcion, version, final["version"], perdidos])
    with (SALIDA / f"ediciones_{VARIANTE}.csv").open("a", newline="", encoding="utf-8") as fd:
        csv.writer(fd).writerows(filas)
    assert all(fila[5] in (200, 400) and fila[6] in (200, 400) for fila in filas), filas
    perdidas = sum(fila[-1] > 0 for fila in filas)
    assert perdidas == 0, f"{perdidas} de {len(filas)} repeticiones perdieron un cambio aceptado"
