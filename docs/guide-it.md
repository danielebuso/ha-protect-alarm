# Usare Protect Alarm

[Installazione](it.md) · [English](guide.md)

## Profili e sensori

Scegli due entità allarme dello stesso registratore nell’integrazione ufficiale UniFi Protect. Ciascuna deve riportare `armed_away` quando il relativo profilo è attivo. **Disinserito** riguarda soltanto i due profili scelti.

Puoi usare la card anche senza tablet. Se usi Kiosk, abbina HA 0.2.0b1 al plugin 0.4.0-beta.1. Entrambi leggono il formato 3.

1. Assegna fino a 32 contatti e rilevatori di movimento a Night, Away o entrambi, seguendo le regole di Protect. Ogni nuova proposta parte da **Solo visualizzazione**.
2. Lascia vuota la zona per usare l’area HA dell’entità o del dispositivo. Per raggruppare più sensori, scrivi lo stesso nome di zona. I contatti nascosti nella panoramica restano inclusi nelle verifiche.
3. Verifica quanti contatti vengono controllati per ciascun profilo. Se abiliti i comandi e un profilo è privo di contatti, devi confermarlo esplicitamente.

La card si carica automaticamente. Se usi YAML, sostituisci l’ID di esempio con quello del pannello unificato.

```yaml
type: custom:protect-alarm-card
entity: alarm_control_panel.allarme_casa
show_sensors: true
```

## Ultimo movimento e ultima apertura

Quando è disponibile, il pannello usa l’orario di **Ultimo movimento rilevato** dello stesso dispositivo UniFi Protect. Questa entità è disabilitata per impostazione predefinita. Puoi abilitarla dalla pagina del dispositivo in Home Assistant. Il pannello lascia invariate le impostazioni delle entità.

Per i contatti e per i rilevatori senza quell’orario, il pannello osserva i passaggi da `off` a `on`. Una chiusura, il ritorno a riposo o il passaggio da indisponibile ad attivo non generano un nuovo evento. Più movimenti consecutivi possono contare come uno solo se il sensore rimane attivo. Il campo `last_open` di Protect può indicare un cambio di stato, quindi da solo non conferma un’apertura.

All’avvio il pannello cerca nella cronologia fino a sette giorni di eventi dei sensori visibili. Se Recorder è disattivato o esclude il sensore, restano disponibili gli eventi osservati in tempo reale. Gli orari seguono il fuso di Home Assistant. Tocca un sensore per distinguere l’evento dall’ultimo cambio di stato. Se manca un orario affidabile, la seconda riga rimane nascosta.

## Avvisi

- **Porta o finestra aperta** — Controlla nome e zona prima di confermare. Protect potrebbe rifiutare l’inserimento.
- **Manomissione** — Una segnalazione o un canale antimanomissione previsto ma indisponibile richiedono conferma anche a contatto chiuso.
- **Contatto indisponibile o associazione non valida** — L’inserimento del profilo si blocca. Usa **Riconfigura** per rimuovere o sostituire il sensore e rivedere le associazioni.
- **Esito incerto** — Verifica in Protect prima di riprovare. Non ci sono reinvii automatici.

La luna e la casa indicano una stima basata sullo stato dei sensori all’inserimento. Il triangolo segnala incertezza. Lo stato fisico continua ad aggiornarsi. Se HA riparte ad allarme inserito, la stima ritorna al prossimo ciclo osservato. Le esclusioni effettive di Protect restano sconosciute.

## Accesso e PIN

Il pannello usa i permessi dell’utente HA. Chi può comandare i profili originali conserva il proprio accesso. Chi può leggere il pannello vede negli attributi anche i sensori nascosti.

Il PIN protegge il disinserimento dal pannello unificato. Lascia vuoto l’eventuale codice predefinito di HA. Il pannello salva una derivazione con sale casuale e sospende le verifiche per un minuto dopo cinque errori. Il PIN passa nei dati di servizio HA e può essere visibile agli ascoltatori autorizzati. Usa una connessione protetta ed evita di registrare le chiamate. Il pannello non inoltra il codice a Protect.

La conferma dura 30 secondi. Mantieni gli orologi sincronizzati. HA ricontrolla avvisi e stato prima dell’invio. I servizi standard di HA non aprono il popup e rifiutano l’inserimento in presenza di avvisi. Mantieni disponibili i comandi originali.

## Aggiornamento e ripristino

Fai un backup. Disabilita i comandi sul tablet e in HA. Sostituisci tutta la cartella `custom_components/protect_alarm`, riavvia HA e ricarica la plancia. Verifica le associazioni e riseleziona il pannello se è cambiato l’ID. Per tornare indietro ripristina la cartella precedente, la configurazione HA salvata e il plugin abbinato. Per disinstallare rimuovi le card, la voce dell’integrazione e la relativa cartella, quindi riavvia HA.
