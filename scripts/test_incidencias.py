"""Aceptación del módulo de incidencias sobre proyectos sintéticos y PostgreSQL."""
import json

import pytest
from django.urls import reverse
from tests import factories as f
from tests.fixtures import client
from test_flujos import preparar
from taiga.projects.issues.models import Issue
from criterios_incidencias import CASOS

pytestmark = pytest.mark.django_db
RELACIONES = {
    "milestone": f.MilestoneFactory, "status": f.IssueStatusFactory,
    "severity": f.SeverityFactory, "priority": f.PriorityFactory, "type": f.IssueTypeFactory,
}


def foto(obj):
    return Issue.objects.values("subject", "version", "status_id", "finished_date", "project_id",
                                "priority_id", "type_id", "severity_id", "milestone_id").get(pk=obj["id"])


@pytest.mark.parametrize("codigo", list(CASOS))
def test_incidencia(client, codigo, record_property):
    metodo, entrada, esperado, regla = CASOS[codigo]
    p, abierto, cerrado, titulo, obj, url = preparar(client, "issues")
    record_property("criterio", codigo)
    record_property("esperado", str(esperado))
    v = obj["version"]
    estado = foto(obj)
    assert estado["version"] == v and estado["status_id"] == abierto.pk

    def respuesta(r):
        record_property("observado", str(r.status_code))
        assert r.status_code == esperado, (codigo, r.status_code, r.data)
        return r.data

    def editar(**campos):
        return client.json.patch(url, json.dumps(dict({"version": v}, **campos)), HTTP_ACCEPT_LANGUAGE="en")

    if codigo in ("IS01", "IS02"):
        datos = {"project": p.pk}
        if codigo == "IS02":
            datos["subject"] = ""
        datos = respuesta(client.json.post(reverse("issues-list"), json.dumps(datos)))
        assert "subject" in datos
        assert Issue.objects.filter(project=p).count() == 1
    elif codigo in ("IS03", "IS04", "IS05"):
        version = {"IS03": -1, "IS04": v+1, "IS05": "texto"}[codigo]
        datos = respuesta(editar(version=version, subject="Se conserva el texto anterior"))
        assert "version" in datos
    elif codigo in ("IS06", "IS07"):
        primero = editar(subject="Primera revisión")
        assert primero.status_code == 200 and primero.data["version"] == v+1
        estado = foto(obj)
        assert estado["subject"] == "Primera revisión"
        if codigo == "IS06":
            datos = respuesta(editar(subject="Segunda revisión"))
            assert "version" in datos
        else:
            respuesta(editar(status=cerrado.pk))
            posterior = foto(obj)
            assert posterior["subject"] == "Primera revisión" and posterior["status_id"] == cerrado.pk
            assert posterior["version"] == v+2
    elif codigo in ("IS08", "IS09", "IS10", "IS11"):
        params = {"ref": obj["ref"], "project": p.pk}
        if codigo == "IS09":
            params = {"ref": obj["ref"], "project__slug": p.slug}
        if codigo == "IS10":
            del params["ref"]
        if codigo == "IS11":
            del params["project"]
        datos = respuesta(client.get(reverse("issues-by-ref"), params, HTTP_ACCEPT_LANGUAGE="en"))
        if esperado == 200:
            for campo in ("id", "subject", "status", "project", "ref"):
                assert datos[campo] == obj[campo]
        else:
            # ByRefMixin devuelve el texto directamente con BadRequest.
            assert datos == ("ref param is needed" if codigo == "IS10"
                             else "project or project__slug param is needed")
    elif codigo == "IS12":
        cerrar = editar(status=cerrado.pk)
        assert cerrar.status_code == 200 and cerrar.data["is_closed"]
        assert foto(obj)["finished_date"] is not None
        datos = respuesta(editar(status=abierto.pk, version=cerrar.data["version"]))
        assert not datos["is_closed"] and datos["finished_date"] is None
        posterior = foto(obj)
        assert posterior["finished_date"] is None and posterior["status_id"] == abierto.pk
        assert posterior["version"] == v+2
    elif codigo == "IS13":
        valores = {k: fabrica.create(project=p).pk for k, fabrica in RELACIONES.items()}
        datos = respuesta(editar(**valores))
        posterior = foto(obj)
        for k, pk in valores.items():
            assert datos[k] == pk and posterior[k+"_id"] == pk
        assert posterior["version"] == v+1
    elif codigo in ("IS14", "IS15", "IS16", "IS17", "IS18", "IS19"):
        # Segunda configuración del mismo administrador. Se valida la consistencia de catálogos.
        otro = f.ProjectFactory.create(owner=p.owner)
        f.MembershipFactory.create(project=otro, user=p.owner, is_admin=True)
        campos = list(RELACIONES) if codigo == "IS19" else [list(RELACIONES)[int(codigo[2:])-14]]
        valores = {k: RELACIONES[k].create(project=otro).pk for k in campos}
        datos = respuesta(editar(**valores))
        nombre = "sprint" if campos[0] == "milestone" else campos[0]
        assert datos["_error_message"] == "You don't have permissions to set this " + nombre + " to this issue."
    elif codigo == "IS20":
        primero = editar(milestone=f.MilestoneFactory.create(project=p).pk)
        assert primero.status_code == 200 and foto(obj)["milestone_id"] is not None
        respuesta(editar(milestone=None, version=primero.data["version"]))
        assert foto(obj)["milestone_id"] is None
    else:
        pytest.fail(codigo)
    if esperado >= 400 or metodo == "GET":
        assert foto(obj) == estado, "La lectura o el rechazo modificó datos persistidos"
    record_property("comprobacion", "ok")

