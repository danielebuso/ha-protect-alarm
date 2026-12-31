<!-- ha-marketplace:exclude-start -->
<h1 align="center">
  <img src="../custom_components/protect_alarm/brand/icon.png" width="72" height="72" alt=""><br>
  Protect Alarm per Home Assistant
</h1>
<!-- ha-marketplace:exclude-end -->

<p align="center">Controlla quali porte e finestre sono aperte prima di inserire l’allarme UniFi Protect.</p>

<!-- ha-marketplace:exclude-start -->
<p align="center">
  <a href="https://github.com/danielebuso/ha-protect-alarm/actions/workflows/checks.yml"><img src="https://github.com/danielebuso/ha-protect-alarm/actions/workflows/checks.yml/badge.svg?branch=main&amp;event=push" alt="Build e test"></a>
  &nbsp;·&nbsp; <a href="../README.md">English</a>
  &nbsp;·&nbsp; <a href="https://github.com/danielebuso/kiosk-satellite-protect-alarm">Kiosk Satellite</a>
  &nbsp;·&nbsp; <a href="../dev/README.md">Sviluppo</a>
</p>
<!-- ha-marketplace:exclude-end -->

Inserisci Night o Away, controlla i sensori e disinserisci con il PIN dalla stessa card. Puoi usarla anche senza Kiosk.

<p align="center">
  <img src="media/sensors-it.png" width="30%" alt="Sensori per zona con Night inserito">
  <img src="media/open-it.png" width="30%" alt="Conferma con due porte aperte">
  <img src="media/keypad-it.png" width="30%" alt="Tastierino per disinserire">
</p>

## Prima di inserire l’allarme

Hai lasciato aperta la finestra della cucina? Se fa parte del profilo **Night**, quando lo selezioni la card mostra il nome della finestra e la zona. Puoi chiuderla o confermare che vuoi procedere. Protect potrebbe comunque rifiutare l’inserimento.

Se un contatto è indisponibile, il pannello blocca l’inserimento del profilo che lo usa. Ad esempio, se la basculante è associata solo ad **Away**, puoi ancora inserire Night.

Al rientro tocca **Disinserisci** e digita il PIN. Il codice vale solo per questo pannello. Chi può comandare i profili originali di Protect conserva il proprio accesso.

## Installazione

Servono Home Assistant 2026.12.3 o successivo e due profili di allarme dello stesso registratore nell’integrazione ufficiale UniFi Protect.

1. [Apri Protect Alarm nel Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=danielebuso&repository=ha-protect-alarm&category=integration), aggiungilo come **Integrazione**, installalo e riavvia Home Assistant. Puoi anche incollare `https://github.com/danielebuso/ha-protect-alarm` in **Impostazioni → Marketplace → Aggiungi dal collegamento**.
2. In **Impostazioni → Dispositivi e servizi → Aggiungi integrazione** scegli **Protect Alarm**. Seleziona i profili Night e Away e imposta un PIN di 4–8 cifre. Per la prima verifica lascia i comandi disattivati.
3. Controlla i sensori proposti e il numero di contatti per ciascun profilo. Home Assistant crea un unico pannello per i due profili scelti. Gli altri profili del registratore continuano a funzionare in modo indipendente.

**Installazione manuale** · Scarica `ha-protect-alarm-<versione>.zip` dalle [release](https://github.com/danielebuso/ha-protect-alarm/releases), estrailo nella cartella di configurazione e riavvia Home Assistant.

## Sensori e zone

Puoi configurare fino a 32 contatti e rilevatori di movimento. I nuovi sensori partono in **Solo visualizzazione**. Riproduci le associazioni già impostate in Protect. Ad esempio, la porta d’ingresso può far parte di entrambi i profili e il rilevatore del corridoio solo di Away. Il movimento da solo non richiede conferma.

Lascia vuota la zona per usare l’area di Home Assistant oppure raggruppa più stanze sotto un nome come *Piano terra*. Il pannello controlla anche i contatti nascosti. Dopo aver verificato entrambi i profili, usa **Riconfigura** per abilitare i comandi.

## Aggiungere la card

Modifica la plancia, aggiungi **Protect Alarm** e seleziona il nuovo pannello. L’integrazione include la card e il suo editor visuale. Puoi configurarla senza YAML.

Per avere solo i comandi nella plancia principale, disattiva **Mostra sensori per zona**. Aggiungi la stessa card alla plancia Sicurezza e lascia attiva l’opzione. Le due card condividono PIN, associazioni e controlli prima dell’inserimento.

<p align="center">
  <img src="media/desktop-editor-it.png" width="856" alt="Editor da desktop con Mostra sensori per zona disattivato e anteprima dei comandi Night e Away">
</p>

## Controllare un sensore dopo l’inserimento

La seconda riga mostra **l’ultimo movimento** o **l’ultima apertura**, se disponibili. Il sensore del disimpegno può essere *A riposo* e mostrare *Ultimo movimento · 2 min fa*. Tocca la riga per vedere l’orario esatto, la fonte e l’ultimo cambio di stato.

Nella stessa finestra puoi confrontare lo stato attuale con quello all’inserimento. Tocca l’orologio per vedere fino a cinque variazioni recenti dell’allarme registrate dal pannello.

<p align="center">
  <img src="media/desktop-sensor-it.png" width="48%" alt="Porta laterale chiusa adesso ma aperta all’inserimento di Night">
  <img src="media/desktop-activity-it.png" width="48%" alt="Attività recente con Night inserito alle 22:04">
</p>

La porta laterale si è aperta alle 22:02. Alle 22:04 è stato inserito **Night** e alle 22:07 la porta si è chiusa. Ora lo stato è **Chiusa**, ma il triangolo continua a indicare **Da verificare**. La luna e la casa indicano una **stima** dei sensori attivi all’inserimento. Per conoscere le esclusioni effettive, controlla in Protect.

*Le schermate da telefono e desktop usano dispositivi simulati.*

[Avvisi, permessi e ripristino](guide-it.md) · [Segnala un problema](https://github.com/danielebuso/ha-protect-alarm/issues/new/choose) · [MIT](../LICENSE)
