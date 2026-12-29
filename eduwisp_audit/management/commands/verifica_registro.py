# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Michele Salerno e i contributori di EduWISP
import logging

from django.core.management.base import BaseCommand, CommandError

from eduwisp_audit.models import ultima_impronta, verifica_catena

log = logging.getLogger("eduwisp.audit")


class Command(BaseCommand):
    help = (
        "Controlla la catena del registro (ADR-0047) e scrive l'ultima impronta nel registro "
        "di sistema, da confrontare con le copie tenute altrove. Da lanciare ogni giorno."
    )

    def handle(self, *args, **options):
        n, rotto = verifica_catena()
        if rotto is not None:
            log.error("Registro EduWISP: catena rotta all'evento %s", rotto)
            raise CommandError(f"Catena rotta all'evento {rotto} (controllati {n}).")
        h = ultima_impronta()
        log.warning("Registro EduWISP integro: %s eventi, ultima impronta %s", n, h)
        self.stdout.write(f"Registro integro: {n} eventi\nUltima impronta: {h}")
