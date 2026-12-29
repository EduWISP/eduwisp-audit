# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Michele Salerno e i contributori di EduWISP
"""Registro delle operazioni amministrative, in sola aggiunta.

Gli eventi non si modificano e non si cancellano dall'applicazione. Chi agisce, l'istituto e la
persona coinvolta sono collegati e, in più, copiati come testo: l'evento resta leggibile anche
se l'utente o l'istituto vengono cancellati (per esempio quando si ricrea la demo).

Registro a catena (ADR-0047): ogni evento contiene l'impronta SHA-256 del precedente e del
proprio contenuto. Togliere, cambiare o riordinare un evento rompe la catena.
"""

import hashlib
import json

from django.conf import settings
from django.db import connection, models, transaction
from django.utils import timezone

#: Impronta di partenza della catena.
INIZIO = "0" * 64
#: Numero arbitrario per il blocco consultivo di PostgreSQL che mette in fila le scritture.
_BLOCCO = 470047


def impronta(prev, ev) -> str:
    """Impronta di un evento: solo campi di testo, che restano anche se l'utente si cancella."""
    contenuto = {
        "created_at": ev.created_at.isoformat(),
        "action": ev.action,
        "actor_label": ev.actor_label,
        "organization_label": ev.organization_label,
        "subject_label": ev.subject_label,
        "reason": ev.reason,
        "details": ev.details,
    }
    testo = json.dumps(contenuto, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256((prev + "|" + testo).encode()).hexdigest()


class Action(models.TextChoices):
    VIEW_AS_START = "view_as_start", "inizio «vedi come»"
    VIEW_AS_STOP = "view_as_stop", "fine «vedi come»"
    ACCESS_DENIED = "access_denied", "accesso negato"
    FAMILY_ACCESS_CHOICE = "family_access_choice", "scelta sull'accesso dei familiari"
    APP_UNLOCK = "app_unlock", "sblocco temporaneo di un'app"
    APP_UNLOCK_END = "app_unlock_end", "fine anticipata di uno sblocco"
    APP_REQUEST_DECISION = "app_request_decision", "decisione su una richiesta di app"
    APP_REQUEST_OPINION = "app_request_opinion", "parere della famiglia su una richiesta"
    REPORT_CREATE = "report_create", "nuova segnalazione"
    REPORT_VIEW = "report_view", "apertura di una segnalazione"
    REPORT_UPDATE = "report_update", "cambio di stato o nota su una segnalazione"
    REPORT_DELETE = "report_delete", "cancellazione di una segnalazione scaduta"
    SOS_CREATE = "sos_create", "SOS lanciato da uno studente"
    SOS_VIEW = "sos_view", "apertura di un SOS"
    SOS_UPDATE = "sos_update", "risposta o chiusura di un SOS"
    SOS_DELETE = "sos_delete", "cancellazione di un SOS scaduto"
    AUTHORITY_EXPORT = "authority_export", "estrazione di dati per le autorità"
    LEGAL_HOLD = "legal_hold", "blocco o sblocco della cancellazione per le autorità"
    DASHBOARD_VIEW = "dashboard_view", "apertura della dashboard dei server"
    DASHBOARD_ACTION = "dashboard_action", "azione dalla dashboard dei server"


class ReadOnlyQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise PermissionError("Il registro delle operazioni non si modifica.")

    def delete(self):
        raise PermissionError("Il registro delle operazioni non si cancella.")


class AuditEvent(models.Model):
    created_at = models.DateTimeField("quando", default=timezone.now, editable=False, db_index=True)
    action = models.CharField("operazione", max_length=40, choices=Action.choices)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="+",
        verbose_name="chi",
    )
    actor_label = models.CharField("chi (testo)", max_length=150)
    organization = models.ForeignKey(
        "eduwisp_users.Organization",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="istituto",
    )
    organization_label = models.CharField("istituto (testo)", max_length=200, blank=True)
    subject = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="persona coinvolta",
    )
    subject_label = models.CharField("persona coinvolta (testo)", max_length=150, blank=True)
    reason = models.TextField("motivo", blank=True)
    details = models.JSONField("dettagli", default=dict, blank=True)
    prev_hash = models.CharField("impronta precedente", max_length=64, blank=True, editable=False)
    hash = models.CharField("impronta", max_length=64, blank=True, editable=False, db_index=True)

    objects = ReadOnlyQuerySet.as_manager()

    class Meta:
        verbose_name = "evento"
        verbose_name_plural = "registro delle operazioni"
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.actor_label}: {self.get_action_display()}"

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise PermissionError("Il registro delle operazioni non si modifica.")
        with transaction.atomic():
            if connection.vendor == "postgresql":
                with connection.cursor() as c:
                    c.execute("SELECT pg_advisory_xact_lock(%s)", [_BLOCCO])
            ultimo = AuditEvent.objects.order_by("-id").values_list("hash", flat=True).first()
            # Il JSON si normalizza come lo rilegge il database, per un'impronta stabile.
            self.details = json.loads(json.dumps(self.details or {}, default=str))
            self.created_at = self.created_at or timezone.now()
            self.prev_hash = ultimo or INIZIO
            self.hash = impronta(self.prev_hash, self)
            super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("Il registro delle operazioni non si cancella.")


def verifica_catena():
    """Ripercorre il registro: restituisce (eventi controllati, primo id rotto o None)."""
    prev = INIZIO
    n = 0
    for ev in AuditEvent.objects.order_by("id").iterator():
        n += 1
        if ev.prev_hash != prev or ev.hash != impronta(prev, ev):
            return n, ev.pk
        prev = ev.hash
    return n, None


def ultima_impronta() -> str:
    return AuditEvent.objects.order_by("-id").values_list("hash", flat=True).first() or INIZIO
