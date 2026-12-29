# Changelog — eduwisp-audit

## Non rilasciato / Unreleased

- Voci della dashboard dei server: `dashboard_view` e `dashboard_action` al posto di `console_view` e `console_action`. Le voci già scritte restano come sono, perché il registro è a catena. / *Server dashboard entries renamed; past entries untouched (hash chain).*

- Azioni della console dei server nel registro: apertura e azioni (ADR-0044, analisi dei rischi R9). / *Server console actions.*

- `con_firma()`: gli eventi registrati durante un'azione firmata dal telefono riportano la firma (ADR-0047). / *Signed actions recorded in the audit log.*

- Registro a catena (ADR-0047): ogni evento ha l'impronta SHA-256 del precedente; la migrazione la calcola sugli eventi esistenti. Comando `verifica_registro` da lanciare ogni giorno. / *Hash-chained audit log.*

- Azioni `authority_export` (estrazione di dati per le autorità) e `legal_hold` (blocco della cancellazione). / *Authority export and legal hold actions.*

- Azioni dell'SOS (ADR-0045): lancio, apertura, risposta o chiusura, cancellazione.

- Azioni del registro per le segnalazioni (ADR-0043): nuova, apertura, cambio di stato o nota, cancellazione. / *Audit actions for reports.*

- Creazione del repository (fase di progettazione). / *Repository created (design phase).*
- Licenza AGPL-3.0-or-later con termini aggiuntivi (sezione 7), publiccode.yml e controllo DCO. / *AGPL-3.0-or-later licence with additional terms, publiccode.yml and DCO check.*
- Prototipo v0: registro delle operazioni in sola aggiunta (`AuditEvent`, `record()`), consultabile solo dagli amministratori di sistema; primo uso il «vedi come» (ADR-0018). / *v0 prototype: append-only audit log, superuser read-only admin; first used by "view as".*
- Evento `family_access_choice` ed eventi registrati da un dispositivo (`actor_label`), ADR-0018. / *`family_access_choice` event and device-originated events.*
- Eventi `app_unlock` e `app_unlock_end` per gli sblocchi temporanei delle app (ADR-0019). / *App unlock events.*
- Eventi `app_request_decision` e `app_request_opinion` per le richieste di app (ADR-0021). / *App request events.*
