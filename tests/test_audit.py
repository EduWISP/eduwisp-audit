# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Michele Salerno e i contributori di EduWISP
import pytest
from django.contrib.auth import get_user_model
from eduwisp_users.models import Organization

from eduwisp_audit.log import record
from eduwisp_audit.models import Action, AuditEvent

pytestmark = pytest.mark.django_db


@pytest.fixture
def admin_user():
    return get_user_model().objects.create_superuser("admin", password="x")


def test_registra_e_conserva_il_testo(admin_user):
    scuola = Organization.objects.create(name="Liceo Fittizio", slug="liceo")
    docente = get_user_model().objects.create_user("prof")
    ev = record(
        Action.VIEW_AS_START, actor=admin_user, organization=scuola, subject=docente, role="teacher"
    )
    docente.delete()
    scuola.delete()
    ev = AuditEvent.objects.get(pk=ev.pk)
    assert ev.subject is None and ev.subject_label == "prof"
    assert ev.organization is None and ev.organization_label == "Liceo Fittizio"
    assert ev.details == {"role": "teacher"}


def test_non_si_modifica_ne_si_cancella(admin_user):
    ev = record(Action.ACCESS_DENIED, actor=admin_user)
    ev.reason = "altro"
    with pytest.raises(PermissionError):
        ev.save()
    with pytest.raises(PermissionError):
        ev.delete()
    with pytest.raises(PermissionError):
        AuditEvent.objects.all().delete()
    with pytest.raises(PermissionError):
        AuditEvent.objects.update(reason="x")
    assert AuditEvent.objects.get().reason == ""


def test_admin_solo_lettura_e_solo_superuser(client, admin_user):
    ev = record(Action.ACCESS_DENIED, actor=admin_user)
    client.force_login(admin_user)
    assert client.get("/school/eduwisp_audit/auditevent/").status_code == 200
    assert client.get(f"/school/eduwisp_audit/auditevent/{ev.pk}/delete/").status_code == 403
    assert client.get("/school/eduwisp_audit/auditevent/add/").status_code == 403
    # Chi non ha un ruolo di scuola non entra nell'amministrazione: viene rimandato al login.
    staff = get_user_model().objects.create_user("staff", password="x", is_staff=True)
    client.force_login(staff)
    assert client.get("/school/eduwisp_audit/auditevent/").status_code == 302


def test_evento_di_un_dispositivo():
    ev = record(
        Action.FAMILY_ACCESS_CHOICE, actor=None, actor_label="dispositivo TAB-0001", granted=False
    )
    assert ev.actor is None and ev.actor_label == "dispositivo TAB-0001"


def test_catena_integra_e_manomissione(admin_user):
    from django.core.management import CommandError, call_command
    from django.db import connection

    from eduwisp_audit.models import INIZIO, verifica_catena

    a = record(Action.VIEW_AS_START, actor=admin_user, role="teacher")
    b = record(Action.VIEW_AS_START, actor=admin_user, role="guardian")
    assert a.prev_hash == INIZIO and b.prev_hash == a.hash
    assert verifica_catena() == (2, None)
    call_command("verifica_registro")
    # Chi scrive direttamente nel database rompe la catena, e si vede.
    with connection.cursor() as c:
        c.execute("UPDATE eduwisp_audit_auditevent SET reason = 'cambiato' WHERE id = %s", [a.pk])
    assert verifica_catena() == (1, a.pk)
    with pytest.raises(CommandError):
        call_command("verifica_registro")


def test_evento_tolto_rompe_la_catena(admin_user):
    from django.db import connection

    from eduwisp_audit.models import verifica_catena

    a = record(Action.VIEW_AS_START, actor=admin_user)
    b = record(Action.VIEW_AS_START, actor=admin_user)
    record(Action.VIEW_AS_START, actor=admin_user)
    with connection.cursor() as c:
        c.execute("DELETE FROM eduwisp_audit_auditevent WHERE id = %s", [b.pk])
    assert verifica_catena()[1] is not None
    assert a.hash


def test_firma_dell_azione_nel_registro(admin_user):
    from eduwisp_audit.log import con_firma

    with con_firma({"firmata": True, "chiave": 7}):
        ev = record(Action.VIEW_AS_START, actor=admin_user, role="x")
    fuori = record(Action.VIEW_AS_START, actor=admin_user)
    assert ev.details == {"role": "x", "firma": {"firmata": True, "chiave": 7}}
    assert "firma" not in fuori.details
