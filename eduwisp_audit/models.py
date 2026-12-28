# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Michele Salerno e i contributori di EduWISP
"""Registro delle operazioni amministrative, in sola aggiunta.

Gli eventi non si modificano e non si cancellano dall'applicazione. Chi agisce, l'istituto e la
persona coinvolta sono collegati e, in più, copiati come testo: l'evento resta leggibile anche
se l'utente o l'istituto vengono cancellati (per esempio quando si ricrea la demo).
"""

from django.conf import settings
from django.db import models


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


class ReadOnlyQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise PermissionError("Il registro delle operazioni non si modifica.")

    def delete(self):
        raise PermissionError("Il registro delle operazioni non si cancella.")


class AuditEvent(models.Model):
    created_at = models.DateTimeField("quando", auto_now_add=True, db_index=True)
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
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("Il registro delle operazioni non si cancella.")
