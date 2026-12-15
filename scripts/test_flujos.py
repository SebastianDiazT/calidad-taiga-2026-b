"""Casos de aceptación comunes a las tres API de Taiga. Solo datos sintéticos."""
import csv
import io
import json
import os
import time
import uuid
from pathlib import Path

import psutil
import pytest
from django.urls import reverse
from tests import factories as f
from tests.fixtures import client  # fixture original de Taiga

pytestmark = pytest.mark.django_db
SALIDA = Path(os.environ["CAS_OUT"])
MODS = {
    "tasks": (f.TaskStatusFactory, "default_task_status"),
    "issues": (f.IssueStatusFactory, "default_issue_status"),
    "userstories": (f.UserStoryStatusFactory, "default_us_status")
}

def preparar(client, modulo):
    """Un proyecto, un miembro administrador y dos estados diferenciables."""
    user = f.UserFactory.create()
    p = f.ProjectFactory.create(owner=user)
    factory, attr = MODS[modulo]
    inicial = factory.create(project=p, is_closed=False)
    final = factory.create(project=p, is_closed=True)
    setattr(p, attr, inicial)
    setattr(p, modulo + "_csv_uuid", uuid.uuid4().hex)
    if modulo == "issues":
        p.default_priority = f.PriorityFactory.create(project=p)
        p.default_severity = f.SeverityFactory.create(project=p)
        p.default_issue_type = f.IssueTypeFactory.create(project=p)
    p.save()
    f.MembershipFactory.create(project=p, user=user, is_admin=True)
    client.login(user)
    titulo = "Revisión, equipo de calidad"
    alta = client.json.post(reverse(modulo+"-list"),
                            json.dumps({"project":p.pk,"subject":titulo}))
    assert alta.status_code == 201, alta.data
    assert alta.data["subject"] == titulo and alta.data["status"] == inicial.pk
    url = reverse(modulo+"-detail",kwargs={"pk":alta.data["id"]})
    return p, inicial, final, titulo, alta.data, url

@pytest.mark.parametrize("modulo", MODS)
@pytest.mark.parametrize("accion", ["alta", "lectura", "cambio", "csv", "filtros", "version"])
def test_contrato(client, modulo, accion):
    p, inicial, final, titulo, obj, url = preparar(client, modulo)
    if accion == "alta":
        assert obj["id"] > 0 and obj["project"] == p.pk
    elif accion == "lectura":
        r = client.get(url)
        assert r.status_code == 200 and r.data["subject"] == titulo
        assert r.data["id"] == obj["id"] and r.data["status"] == inicial.pk
    elif accion == "cambio":
        r = client.json.patch(url,json.dumps({"version":obj["version"],"status":final.pk}))
        assert r.status_code == 200, r.data
        assert r.data["status"] == final.pk
        lectura = client.get(url)
        assert lectura.status_code == 200 and lectura.data["status"] == final.pk
        assert lectura.data["version"] > obj["version"]
    elif accion == "csv":
        export = reverse(modulo+"-csv")
        r = client.get(export, {"uuid":getattr(p, modulo+"_csv_uuid")})
        assert r.status_code == 200
        rows = list(csv.DictReader(io.StringIO(r.content.decode("utf-8-sig"))))
        assert len(rows)==1 and rows[0]["subject"] == titulo
        assert int(rows[0]["id"]) == obj["id"]
    elif accion == "filtros":
        r = client.get(reverse(modulo+"-filters-data"), {"project":p.pk})
        assert r.status_code == 200
        estados = {s["id"]: s["count"] for s in r.data["statuses"]}
        assert estados[inicial.pk] == 1 and estados[final.pk] == 0
    elif accion == "version":
        r = client.json.patch(url,json.dumps({"status":final.pk}))
        assert r.status_code == 400 and "version" in r.data
        assert client.get(url).data["status"] == inicial.pk

@pytest.mark.parametrize("modulo", MODS)
def test_tiempo(client, modulo):
    p, inicial, final, titulo, obj, url = preparar(client, modulo)
    for _ in range(5):
        assert client.get(url).status_code == 200
    proceso = psutil.Process()
    resultados = []
    for i in range(50):
        cpu = time.process_time_ns()
        inicio = time.perf_counter_ns()
        r = client.get(url)
        duracion = time.perf_counter_ns() - inicio
        trabajo = time.process_time_ns() - cpu
        ok = r.status_code == 200 and r.data["id"] == obj["id"] and r.data["subject"] == titulo
        resultados.append([modulo, i+1, round(duracion/1e6,4),r.status_code,int(ok),
                           round(trabajo/1e6,4),round(proceso.memory_info().rss/1048576,2)])
    with (SALIDA / f"tiempos_{modulo}.csv").open("w",newline="",encoding="utf-8") as fd:
        w = csv.writer(fd)
        w.writerow(["modulo","muestra","ms","http","correcta","cpu_proceso_ms","rss_proceso_MiB"])
        w.writerows(resultados)
    assert all(row[4] for row in resultados)
