"""Control posterior separado. Ejercita la exclusión de propietarios sin elementos."""
import pytest
from django.urls import reverse
from tests import factories as f
from tests.fixtures import client
from test_flujos import preparar


@pytest.mark.django_db
@pytest.mark.parametrize("modulo", ["tasks", "issues"])
def test_propietario_sin_elementos(client, modulo):
    proyecto, _, _, _, obj, _ = preparar(client, modulo)
    invitado = f.UserFactory.create()
    f.MembershipFactory.create(project=proyecto, user=invitado)
    r = client.get(reverse(modulo+"-filters-data"), {"project": proyecto.pk})
    assert r.status_code == 200
    conteos = {u["id"]: u["count"] for u in r.data["owners"]}
    assert conteos[obj["owner"]] == 1
    assert invitado.id not in conteos
