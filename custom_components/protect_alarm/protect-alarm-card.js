// Protect Alarm · Home Assistant. No external resources.
(() => {
  "use strict";
  const tag = "protect-alarm-card";
  if (customElements.get(tag)) return;
  const escapeText = (value) =>
    String(value ?? "").replace(
      /[&<>"']/g,
      (ch) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[ch],
    );
  const icon = (id) =>
    `<ha-icon aria-hidden="true" icon="mdi:${id}"></ha-icon>`;
  const button = (key, content, cls = "", label = "") =>
    `<button type="button" class="${cls}" data-action="${key}" ${label ? 'aria-label="' + escapeText(label) + '"' : ""}>${content}</button>`;
  // Languages are generated from ui/*.json by dev/languages.py.
  // prettier-ignore
  const messages = {
    "en": {
      "lastMotion": "Last motion",
      "lastOpen": "Last opened",
      "shortMotion": "Motion",
      "shortOpen": "Opened",
      "source": "Event source",
      "justNow": "just now",
      "minutesAgo": "{n} min ago",
      "yesterday": "yesterday",
      "today": "today",
      "lastChange": "Last change",
      "unconfirmed": "Unconfirmed · check Protect",
      "tampering": "Tampering",
      "nA": "N/A",
      "motion": "Motion",
      "idle": "Idle",
      "open": "Open",
      "closed": "Closed",
      "offlineWait": "HA offline · waiting for updated data",
      "refreshRequired": "Update Protect Alarm and refresh the dashboard.",
      "choosePanel": "Select an available Protect Alarm panel in HA.",
      "disarm": "Disarm",
      "waitingForProtect": "Waiting for Protect…",
      "controlsPausedCheckProtect": "Controls paused · check Protect",
      "readOnlyStatus": "Read only · control disabled in HA",
      "homeAlarm": "Home alarm",
      "recentActivity": "Recent activity",
      "other": "Other",
      "sensorSingular": " sensor · ",
      "sensorPlural": " sensors · ",
      "areaSingular": " area",
      "areaPlural": " areas",
      "estimate": "Estimate ",
      "checkSuffix": " to check",
      "estimateUnavailable": "Estimate unavailable",
      "noVisibleForProfile": " · No visible sensors for this profile",
      "sensors": "Sensors",
      "reviewSetup": "Review setup",
      "tamperNA": "Tamper N/A",
      "checkLabel": ", to check",
      "estimateLabel": ", estimated participation",
      "noActivity": "No changes since HA started watching the profiles.",
      "area": "Area",
      "state": "State",
      "profiles": "Profiles",
      "displayOnly": "Display only",
      "atArming": "At arming",
      "estimateFor": "Estimate for ",
      "unavailable": "Unavailable",
      "toCheck": "To check",
      "estimatedParticipation": "Estimated participation",
      "battery": "Battery",
      "tamperSensor": "Tamper sensor",
      "detected": "Detected",
      "none": "None",
      "armingNotObserved": "Arming not observed.",
      "estimateHelp": "Based on the state at arming. Check Protect for bypasses.",
      "readOnlyKeypad": "Read only. Enable control in the HA integration to use the keypad.",
      "clear": "Clear",
      "backspace": "Backspace",
      "enterPin": "Enter PIN",
      "askArm": "Arm {profile}?",
      "armingTitle": "Arming {profile}",
      "contactsChanged": "Contacts changed. Review before confirming.",
      "reviewSensorConfiguration": "Review sensor configuration",
      "tamperingDetected": "Tampering detected",
      "tamperSensorUnavailable": "Tamper sensor unavailable",
      "unavailableContacts": "Unavailable contacts",
      "openContact": "open contact",
      "openContacts": "open contacts",
      "mayRefuse": "Protect may refuse to arm.",
      "closedContact": "1 contact closed",
      "closedContacts": "{n} contacts closed",
      "blockedContact": "Arming blocked. Check the sensor and try again.",
      "noContactChecks": "No contact checks configured for this profile.",
      "cancel": "Cancel",
      "armAnyway": "Arm anyway",
      "arm": "Arm",
      "close": "Close",
      "Digits": " digits",
      "unconfirmedWait": "Unconfirmed · wait ",
      "armUnconfirmed": "Arming unconfirmed · check Protect",
      "disarmUnconfirmed": "Disarming unconfirmed · check Protect",
      "sensor": "Sensor",
      "estimatedProfile": "Estimated profile",
      "optionalName": "Optional name",
      "optionalArea": "Optional area",
      "showInOverview": "Show in overview",
      "disarmed": "Disarmed",
      "armed_night": "Night armed",
      "armed_away": "Away armed",
      "arming": "Arming",
      "disarming": "Disarming",
      "pending": "Entry delay",
      "conflict": "Two active profiles",
      "inconsistent": "Check Protect",
      "triggered": "{profile} alarm triggered",
      "noProfileTriggered": "alarm triggered",
      "selectPanel": "Choose a panel",
      "showSensors": "Show sensors by area",
      "PA_CHANGED": "State changed · review again",
      "PA_PIN": "Incorrect PIN",
      "PA_LOCKED": "Too many attempts · wait one minute",
      "PA_EXPIRED": "Review expired · check device clock",
      "PA_BUSY": "Command in progress",
      "PA_DISABLED": "Control disabled",
      "PA_BLOCKED": "Review sensors in HA",
      "PA_REJECTED": "Request refused · check Protect",
      "PA_UNCONFIRMED": "Unconfirmed · check Protect"
    },
    "it": {
      "lastMotion": "Ultimo movimento",
      "lastOpen": "Ultima apertura",
      "shortMotion": "Movimento",
      "shortOpen": "Apertura",
      "source": "Fonte dell’evento",
      "justNow": "adesso",
      "minutesAgo": "{n} min fa",
      "yesterday": "ieri",
      "today": "oggi",
      "lastChange": "Ultimo cambio",
      "unconfirmed": "Esito non confermato · verifica Protect",
      "tampering": "Manomissione",
      "nA": "N/D",
      "motion": "Movimento",
      "idle": "A riposo",
      "open": "Aperta",
      "closed": "Chiusa",
      "offlineWait": "HA non disponibile · in attesa di dati aggiornati",
      "refreshRequired": "Aggiorna Protect Alarm e ricarica la plancia.",
      "choosePanel": "Seleziona un pannello Protect Alarm disponibile in HA.",
      "disarm": "Disinserisci",
      "waitingForProtect": "Attendo conferma da Protect…",
      "controlsPausedCheckProtect": "Comandi sospesi · verifica Protect",
      "readOnlyStatus": "Sola lettura · comandi disabilitati in HA",
      "homeAlarm": "Allarme casa",
      "recentActivity": "Attività recente",
      "other": "Altri",
      "sensorSingular": " sensore · ",
      "sensorPlural": " sensori · ",
      "areaSingular": " zona",
      "areaPlural": " zone",
      "estimate": "Stima ",
      "checkSuffix": " da verificare",
      "estimateUnavailable": "Stima non disponibile",
      "noVisibleForProfile": " · Nessun sensore visibile per questo profilo",
      "sensors": "Sensori",
      "reviewSetup": "Da riconfigurare",
      "tamperNA": "Antimanomissione N/D",
      "checkLabel": ", da verificare",
      "estimateLabel": ", abilitazione stimata",
      "noActivity": "Nessuna variazione da quando HA osserva i profili.",
      "area": "Zona",
      "state": "Stato",
      "profiles": "Profili",
      "displayOnly": "Solo visualizzazione",
      "atArming": "All’inserimento",
      "estimateFor": "Stima per ",
      "unavailable": "Non disponibile",
      "toCheck": "Da verificare",
      "estimatedParticipation": "Abilitazione stimata",
      "battery": "Batteria",
      "tamperSensor": "Antimanomissione",
      "detected": "Rilevata",
      "none": "Nessuna",
      "armingNotObserved": "Inserimento non osservato.",
      "estimateHelp": "La stima si basa sullo stato all’inserimento. Verifica eventuali esclusioni in Protect.",
      "readOnlyKeypad": "Sola lettura. Abilita i comandi nell’integrazione HA per usare il tastierino.",
      "clear": "Cancella tutto",
      "backspace": "Cancella ultima cifra",
      "enterPin": "Inserisci il PIN",
      "askArm": "Inserire {profile}?",
      "armingTitle": "Inserimento {profile}",
      "contactsChanged": "I contatti sono cambiati. Ricontrolla prima di confermare.",
      "reviewSensorConfiguration": "Sensori da riconfigurare",
      "tamperingDetected": "Manomissione rilevata",
      "tamperSensorUnavailable": "Antimanomissione non disponibile",
      "unavailableContacts": "Contatti non disponibili",
      "openContact": "contatto aperto",
      "openContacts": "contatti aperti",
      "mayRefuse": "Protect potrebbe rifiutare l’inserimento.",
      "closedContact": "1 contatto chiuso",
      "closedContacts": "{n} contatti chiusi",
      "blockedContact": "Inserimento bloccato. Controlla il sensore e riprova.",
      "noContactChecks": "Nessun contatto da verificare configurato per questo profilo.",
      "cancel": "Annulla",
      "armAnyway": "Inserisci comunque",
      "arm": "Inserisci",
      "close": "Chiudi",
      "Digits": " cifre",
      "unconfirmedWait": "Esito incerto · attendi ",
      "armUnconfirmed": "Inserimento non confermato · verifica Protect",
      "disarmUnconfirmed": "Disinserimento non confermato · verifica Protect",
      "sensor": "Sensore",
      "estimatedProfile": "Profilo stimato",
      "optionalName": "Nome facoltativo",
      "optionalArea": "Zona facoltativa",
      "showInOverview": "Mostra nella panoramica",
      "disarmed": "Disinserito",
      "armed_night": "Night inserito",
      "armed_away": "Away inserito",
      "arming": "Inserimento",
      "disarming": "Disinserimento",
      "pending": "Ingresso",
      "conflict": "Due profili attivi",
      "inconsistent": "Verifica Protect",
      "triggered": "Allarme {profile} scattato",
      "noProfileTriggered": "Allarme scattato",
      "selectPanel": "Scegli il pannello",
      "showSensors": "Mostra sensori per zona",
      "PA_CHANGED": "Stato cambiato · ripeti la verifica",
      "PA_PIN": "PIN errato",
      "PA_LOCKED": "Troppi tentativi · attendi un minuto",
      "PA_EXPIRED": "Conferma scaduta · controlla l’ora del dispositivo",
      "PA_BUSY": "Comando in corso",
      "PA_DISABLED": "Comandi disabilitati",
      "PA_BLOCKED": "Verifica i sensori in HA",
      "PA_REJECTED": "Comando rifiutato · verifica Protect",
      "PA_UNCONFIRMED": "Esito non confermato · verifica Protect"
    }
  };
  const languageOf = (hass) => {
    const code = (hass?.language || hass?.locale?.language || "en")
      .toLowerCase()
      .split(/[-_]/)[0];
    return Object.hasOwn(messages, code) ? code : "en";
  };
  const style = `
:host{display:block;color:var(--primary-text-color);font-family:var(--ha-font-family-body,var(--paper-font-body1_-_font-family,Roboto,Arial,sans-serif));--pa-bg:var(--ha-card-background,var(--card-background-color,light-dark(#fff,#202329)));--pa-muted:var(--secondary-text-color);--pa-line:var(--divider-color);--pa-soft:color-mix(in srgb,var(--primary-text-color) 7%,var(--pa-bg));--pa-blue:light-dark(#046d99,#8cccff);--pa-amber:light-dark(#8f4b00,#ffca78);--pa-night:light-dark(#6941b5,#cbb4ff);--pa-away:light-dark(#a43d50,#ffada6);--pa-alert:light-dark(#b3212b,#ff9994);--pa-on:light-dark(#fff,#14121a);--tone:var(--pa-blue);font-size:14px;line-height:1.35;container-type:inline-size}
*{box-sizing:border-box}
ha-card{display:block;overflow:hidden;padding:0;border-radius:var(--ha-card-border-radius,20px);background:var(--pa-bg);color:var(--primary-text-color)}
ha-icon{display:inline-flex;flex:none;--mdc-icon-size:21px}
button{color:inherit;cursor:pointer;font:inherit;letter-spacing:inherit;background:none;border:0;min-height:44px;display:flex;align-items:center;justify-content:center;gap:8px;padding:0;touch-action:manipulation;border-radius:14px}
button:active{opacity:.68}
button:disabled{opacity:.55;cursor:default}
button:focus-visible{outline:2px solid var(--primary-color);outline-offset:-2px}
h2,h3,p{line-height:1.25;margin:0}
h2{font-size:22px;letter-spacing:-.03em;font-weight:600;overflow-wrap:anywhere}
h3{font-size:17px;font-weight:550;letter-spacing:-.02em}
small{font-size:13px;font-weight:500;line-height:1.35;color:var(--pa-muted)}
strong{font-weight:550}
.control{padding:16px;background:linear-gradient(115deg,color-mix(in srgb,var(--tone) 7%,var(--pa-bg)),var(--pa-bg) 70%)}
.hero,.header,.actions,.info,.item,.modalTitle{display:flex;align-items:center;gap:10px}
.hero>div{flex:1;min-width:0}
.hero small{display:block;margin-bottom:3px;overflow-wrap:anywhere}
.hero .big{width:53px;height:53px;color:var(--tone)}
.hero .big ha-icon{--mdc-icon-size:31px}
.hero .critical{color:var(--pa-alert);font-size:19px}
.iconbtn{width:44px;border-radius:50%;color:var(--pa-muted);flex:none}
.actions{margin-top:14px;flex-wrap:wrap}
.actions button,.submit{flex:1;min-height:48px;color:var(--pa-on);font-size:15px;font-weight:600;background:var(--tone);padding:4px 11px}
.actions .arm{color:var(--tone);background:color-mix(in srgb,var(--tone) 13%,var(--pa-bg))}
.actions .cancel{background:var(--pa-soft);color:var(--primary-text-color)}
dialog .actions{margin-top:20px;gap:10px}
dialog .actions button,.submit{border-radius:28px;min-height:50px;font-size:16px}
dialog .actions .cancel{flex:.75}
dialog .actions .wide{flex:auto}
dialog .actions .only{flex:1}
.status{color:var(--pa-muted);margin-top:12px;line-height:1.35}
.status:empty{display:none}
.header{margin:16px 5px 9px;justify-content:space-between}
.header small{text-align:right;font-size:12px}
.zone{margin:0 14px;padding:10px 0 6px}
.zone+.zone{border-top:1px solid var(--pa-line)}
.zone h3{display:flex;align-items:center;font-size:13px;color:var(--pa-muted);line-height:1.4;margin-bottom:3px;letter-spacing:0;overflow-wrap:anywhere}
.item{width:100%;text-align:left;justify-content:flex-start;min-height:50px;gap:11px;line-height:1.18}
.item>strong{flex:1;min-width:0;overflow-wrap:anywhere}
.item:has(.when){min-height:56px;padding-block:6px}
.when{display:block;color:var(--pa-muted);font-size:12px;line-height:1.28;margin-top:3px;font-weight:400;font-variant-numeric:tabular-nums}
.when .brief{display:none}
@container(max-width:350px){.when .brief{display:inline}.when .long{display:none}}
.item>ha-icon{--mdc-icon-size:16px;color:var(--pa-muted);margin-left:-7px}
.item small{font-size:12px;text-align:right;color:var(--fg)}
.orb{display:grid;place-items:center;flex:none;width:35px;height:35px;background:color-mix(in srgb,currentColor 12%,var(--pa-bg));color:var(--fg);border-radius:50%;position:relative}
.orb ha-icon{--mdc-icon-size:20px}
.badge{display:grid;place-items:center;position:absolute;bottom:-3px;right:-4px;width:19px;height:19px;border-radius:50%;color:var(--pa-on);background:var(--b);border:1.5px solid var(--pa-bg)}
.badge ha-icon{--mdc-icon-size:13px}
dialog{background:var(--pa-bg);color:var(--primary-text-color);border:1px solid var(--pa-line);border-radius:24px;padding:16px 20px 20px;width:min(410px,calc(100vw - 24px));max-width:100%;max-height:92dvh;overflow:auto;box-shadow:0 8px 48px #0003;overscroll-behavior:contain}
dialog::backdrop{background:#080b1877;backdrop-filter:blur(2px)}
.modalTitle{margin:0 0 10px;justify-content:space-between}
.modalTitle h3{font-size:20px;overflow-wrap:anywhere}
.modalTitle button{margin-right:-8px}
dialog p{margin:12px 0;color:var(--pa-muted);line-height:1.5}
.info{justify-content:space-between;border-bottom:1px solid var(--pa-line);min-height:42px;padding-block:6px;overflow-wrap:anywhere}
.info>span{color:var(--pa-muted)}
.info strong{text-align:right}
.warn{display:flex;color:var(--pa-amber);font-size:15px;font-weight:600;align-items:center;gap:7px;margin:6px 0}
.review{display:flex;align-items:center;gap:13px;margin:5px 0 12px}
.review h3{font-size:22px;overflow-wrap:anywhere}
.review .orb{--fg:var(--tone);height:45px;width:45px}
.review .orb ha-icon{--mdc-icon-size:24px}
.summary{display:flex;align-items:center;gap:6px;color:light-dark(#196644,#82dfae);font-size:15px;font-weight:500;margin-top:3px}
.summary ha-icon{--mdc-icon-size:18px}
.pinTitle{position:relative;display:grid;place-items:center;min-height:52px;padding:0 40px;margin-bottom:12px}
.pinTitle h3{font-size:20px;text-align:center;overflow-wrap:anywhere}
.pinTitle button{position:absolute;inset-inline-end:-5px}
.keypad{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
.keypad button{background:var(--pa-soft);font-size:28px;min-height:64px;border-radius:18px;font-weight:500;font-variant-numeric:tabular-nums}
.keypad .fn{font-size:22px;background:transparent;color:var(--pa-muted)}
.keypad .fn ha-icon{--mdc-icon-size:25px}
.dots:not([hidden]){display:flex;gap:clamp(6px,3vw,12px);justify-content:center;align-items:center}
.dots i{width:13px;height:13px;border:2px solid var(--pa-muted);border-radius:100%}
.dots .filled{background:var(--tone);border-color:var(--tone)}
.submit{margin-top:14px;width:100%;min-height:54px}
.submit:disabled{background:var(--pa-soft);color:var(--pa-muted);opacity:1}
@container(max-width:350px){.hero .big{width:43px;height:43px}.hero .big ha-icon{--mdc-icon-size:26px}.control{padding:13px}.hero h2{font-size:20px}.hero .critical{font-size:16px}.zone{margin-inline:11px}.item{gap:9px;font-size:13px}.item small{font-size:12px}}
@media(max-width:600px){dialog{position:fixed;inset:auto 0 0 0;margin:0 auto;width:100%;max-width:100%;border-radius:26px 26px 0 0;padding:10px 18px calc(18px + env(safe-area-inset-bottom,0px))}dialog::before{content:"";display:block;width:40px;height:4px;background:color-mix(in srgb,var(--pa-muted) 50%,transparent);margin:0 auto 6px;border-radius:6px}}
@media(max-width:390px){dialog .actions:has(.wide){flex-direction:column-reverse;align-items:stretch}.keypad{gap:8px}}
@media(max-height:535px){.keypad button{min-height:clamp(44px,12dvh,60px);font-size:24px}.keypad{gap:5px}.pinTitle{min-height:44px;margin-bottom:4px}.submit{min-height:44px;margin-top:6px}.modalTitle{margin-bottom:3px}}
`;
  class AlarmCard extends HTMLElement {
    static getConfigElement() {
      return document.createElement(tag + "-editor");
    }
    static getStubConfig(hass) {
      const panels = Object.values(hass.states).filter(
        (s) => s.attributes?.protect_alarm?.version === 3,
      );
      return { entity: panels.length === 1 ? panels[0].entity_id : "" };
    }
    #pin = "";
    constructor() {
      super();
      const root = this.attachShadow({ mode: "open" });
      root.innerHTML = `<style>${style}</style><section></section><dialog aria-labelledby="modal-heading"></dialog>`;
      this.content = root.querySelector("section");
      this.sheet = root.querySelector("dialog");
      this.sheet.addEventListener("cancel", (e) => {
        e.preventDefault();
        this.close();
      });
      this.sheet.addEventListener("click", (e) => {
        if (
          e.target === this.sheet &&
          e.clientY < this.sheet.getBoundingClientRect().top
        )
          this.close();
      });
      root.addEventListener("click", (event) => {
        const key = event.target.closest?.("button")?.dataset.action;
        if (key) this.press(key);
      });
    }
    setConfig(config) {
      if (
        config.entity &&
        !/^alarm_control_panel[.][a-z0-9_]+$/.test(config.entity)
      )
        throw Error("Choose a Protect Alarm entity");
      this.close();
      this.stopWaiting();
      this.config = config;
      this.message = "";
      this.current = null;
      if (this._hass) this.hass = this._hass;
    }
    getCardSize() {
      if (this.config?.show_sensors === false) return 4;
      const visible = this.data?.rows?.filter((s) => s.visible).length || 0;
      return 4 + Math.ceil(visible * 1.25);
    }
    hideReview = () => {
      if (document.hidden) this.close();
      else this.updateTimes();
    };
    lost = () => {
      if (!this.isConnected) return;
      this.offline = true;
      this.close();
      this.stopWaiting();
      this.render();
    };
    ready = () => {
      if (this.isConnected && this._hass) this.hass = this._hass;
    };
    watch(connection) {
      if (this.connection === connection) return;
      this.connection?.removeEventListener?.("disconnected", this.lost);
      this.connection?.removeEventListener?.("ready", this.ready);
      this.connection = connection;
      connection?.addEventListener?.("disconnected", this.lost);
      connection?.addEventListener?.("ready", this.ready);
    }
    connectedCallback() {
      this.activityClock = setInterval(() => this.updateTimes(), 30000);
      document.addEventListener("visibilitychange", this.hideReview);
      this.watch(this._hass?.connection);
      if (this._hass) this.hass = this._hass;
      this.render();
    }
    disconnectedCallback() {
      clearInterval(this.activityClock);
      document.removeEventListener("visibilitychange", this.hideReview);
      this.watch(null);
      this.close();
      if (this.waiting !== undefined) this.message = this.t("unconfirmed");
      this.stopWaiting();
      this.refreshing = null;
    }
    online() {
      return (
        this._hass?.connected !== false &&
        this._hass?.connection?.connected !== false
      );
    }
    async refreshState() {
      if (
        this.refreshing ||
        !this._hass?.callApi ||
        !this.isConnected ||
        !this.config?.entity
      )
        return;
      const entity = this.config.entity,
        request = (this.refreshing = {});
      const previous = this.current;
      try {
        const fresh = await this._hass.callApi("GET", "states/" + entity);
        if (
          this.refreshing !== request ||
          this.current !== previous ||
          !this.online() ||
          !this.offline ||
          entity !== this.config?.entity ||
          fresh?.entity_id !== entity
        )
          return;
        // A REST reply confirms the cache only when it describes the same HA update.
        if (
          fresh.last_updated === previous?.last_updated &&
          fresh.attributes?.protect_alarm?.generation === this.data?.generation
        ) {
          this.offline = false;
          this.render();
        }
      } catch {
        // Keep controls disabled until HA delivers a current panel state.
      } finally {
        if (this.refreshing === request) this.refreshing = null;
      }
    }
    t(key) {
      return messages[this.language]?.[key] ?? messages.en[key];
    }
    set hass(hass) {
      this._hass = hass;
      const language = languageOf(hass);
      this.style.colorScheme = hass.themes?.darkMode ? "dark" : "light";
      if (this.isConnected) this.watch(hass.connection);
      const state = hass.states[this.config?.entity];
      if (!this.online()) {
        this.language = language;
        this.lost();
        return;
      }
      if (this.offline && this.current === state) {
        this.refreshState();
        return;
      }
      this.offline = false;
      if (state === this.current && this.language === language) return;
      const prev = this.data;
      this.current = state;
      this.language = language;
      const d = state?.attributes?.protect_alarm;
      this.data =
        d?.version === 3 &&
        Array.isArray(d.rows) &&
        state.state !== "unavailable"
          ? d
          : null;
      if (this.sheet.open) {
        if (
          !this.data ||
          this.data.generation !== prev?.generation ||
          this.data.active !== prev?.active ||
          this.data.status !== prev?.status ||
          this.data.consistent !== prev?.consistent
        ) {
          this.close();
        } else if (this.dialog === "Night" || this.dialog === "Away") {
          if (this.review(this.dialog).signature !== this.signature) {
            this.open(this.dialog, true);
          }
        } else if (this.dialog?.startsWith("sensor-")) this.open(this.dialog);
      }
      if (
        !this.data ||
        prev?.status !== this.data.status ||
        prev?.active !== this.data.active ||
        prev?.generation !== this.data.generation
      ) {
        this.stopWaiting();
        this.message = "";
      }
      this.render();
    }
    stateName(status, profile) {
      if (status === "triggered")
        return profile
          ? this.t("triggered").replace("{profile}", profile)
          : this.t("noProfileTriggered");
      return (
        this.t(Object.hasOwn(messages.en, status) ? status : "inconsistent") +
        (["arming", "disarming", "pending"].includes(status) && profile
          ? " " + profile
          : "")
      );
    }
    physical(r, value = r.state) {
      if (value === "tamper") return this.t("tampering");
      if (value !== "on" && value !== "off") return this.t("nA");
      if (r.kind === "motion")
        return value === "on" ? this.t("motion") : this.t("idle");
      return value === "on" ? this.t("open") : this.t("closed");
    }
    render() {
      const d = this.data,
        T = (key) => this.t(key);
      if (this.offline) {
        const last =
          d?.status === "triggered"
            ? this.stateName(d.status, d.active) + " · "
            : "";
        this.content.innerHTML = `<ha-card><div class="control"><h3>Protect Alarm</h3><div class="status" role="alert">${escapeText(last)}${T("offlineWait")}</div></div></ha-card>`;
        return;
      }
      if (!d) {
        const bad = this.current?.attributes?.protect_alarm?.version;
        this.content.innerHTML = `<ha-card><div class="control"><h3>Protect Alarm</h3><div class="status">${bad && bad !== 3 ? T("refreshRequired") : T("choosePanel")}</div></div></ha-card>`;
        return;
      }
      const waiting = this.waiting !== undefined;
      const armed = !!d.active;
      const critical = ["triggered", "conflict", "inconsistent"].includes(
        d.status,
      );
      const tone = critical
        ? "alert"
        : armed
          ? d.active === "Night"
            ? "night"
            : "away"
          : "blue";
      this.style.setProperty("--tone", "var(--pa-" + tone + ")");
      const symbol = critical
        ? "shield-alert-outline"
        : d.active === "Night"
          ? "shield-moon-outline"
          : armed
            ? "shield-home-outline"
            : "shield-outline";
      const safe = d.consistent && this.current.state === d.status;
      let controls = "";
      if (safe && !waiting) {
        if (d.status === "disarmed")
          controls = ["Night", "Away"]
            .map((p) =>
              button(
                p,
                icon(
                  p === "Night"
                    ? "moon-waning-crescent"
                    : "home-export-outline",
                ) + p,
                "arm",
              ),
            )
            .join("");
        else if (armed && d.status !== "disarming")
          controls = button("Disarm", icon("lock-open-outline") + T("disarm"));
      }
      const status = waiting
        ? T("waitingForProtect")
        : this.message ||
          (!safe
            ? T("controlsPausedCheckProtect")
            : !d.enabled
              ? T("readOnlyStatus")
              : "");
      const title =
        this.config.name ||
        this.current.attributes.friendly_name ||
        T("homeAlarm");
      const history = button(
        "history",
        icon("history"),
        "iconbtn",
        T("recentActivity"),
      );
      const focus = this.shadowRoot.activeElement?.dataset?.action;
      this.content.innerHTML = `<ha-card><div class="control"><div class="hero"><span class="orb big">${icon(symbol)}</span><div><small>${escapeText(title)}</small><h2 class="${critical ? "critical" : ""}">${escapeText(this.stateName(d.status, d.active))}</h2></div>${history}</div>${controls ? '<div class="actions">' + controls + "</div>" : ""}<div class="status" role="status">${escapeText(status)}</div></div></ha-card>${this.sensors()}`;
      for (const b of this.content.querySelectorAll(".arm"))
        b.style.setProperty(
          "--tone",
          "var(--pa-" + b.dataset.action.toLowerCase() + ")",
        );
      if (focus && !this.sheet.open) {
        this.content
          .querySelector('[data-action="' + CSS.escape(focus) + '"]')
          ?.focus({ preventScroll: true });
      }
    }
    eventInfo(row) {
      const motion = row.kind === "motion";
      const stamp = row.event_at;
      const source = row.event_source;
      const now = Date.now();
      if (
        row.invalid ||
        !Number.isSafeInteger(stamp) ||
        stamp <= 0 ||
        stamp > now / 1000 ||
        !(source === "ha" || (motion && source === "protect"))
      )
        return null;
      const zone = this.data.time_zone || this._hass?.config?.time_zone;
      if (!this.dateFormat || this.dateZone !== zone) {
        this.dateZone = zone;
        const options = {
          year: "numeric",
          month: "2-digit",
          day: "2-digit",
          hour: "2-digit",
          minute: "2-digit",
          hourCycle: "h23",
        };
        try {
          this.dateFormat = new Intl.DateTimeFormat("en-GB", {
            ...options,
            timeZone: zone,
          });
        } catch {
          this.dateFormat = new Intl.DateTimeFormat("en-GB", options);
        }
      }
      const parts = (time) =>
        Object.fromEntries(
          this.dateFormat.formatToParts(time).map((p) => [p.type, p.value]),
        );
      const day = (p) =>
        Date.UTC(Number(p.year), Number(p.month) - 1, Number(p.day));
      const date = parts(stamp * 1000),
        today = parts(now);
      const age = Math.floor((now - stamp * 1000) / 60000);
      const days = (day(today) - day(date)) / 86400000;
      const clock = date.hour + ":" + date.minute;
      const calendar =
        days === 0
          ? this.t("today")
          : days === 1
            ? this.t("yesterday")
            : date.day +
              "/" +
              date.month +
              (date.year === today.year ? "" : "/" + date.year);
      const time =
        days === 0
          ? age === 0
            ? this.t("justNow")
            : age < 60
              ? this.t("minutesAgo").replace("{n}", String(age))
              : clock
          : calendar + " " + clock;
      return {
        label: this.t(motion ? "lastMotion" : "lastOpen"),
        brief: this.t(motion ? "shortMotion" : "shortOpen"),
        time,
        exact: calendar + " " + clock,
        source: source === "protect" ? "UniFi Protect" : "Home Assistant",
      };
    }
    updateTimes() {
      if (document.hidden || !this.data || this.offline) return;
      for (const button of this.content.querySelectorAll(
        '.item[data-action^="sensor-"]',
      )) {
        const row = this.data.rows[Number(button.dataset.action.slice(7))];
        const event = row && this.eventInfo(row);
        const node = button.querySelector(".when time");
        // Only rebuild the list when the date or visibility of an event changes.
        if (event?.exact !== node?.dataset.exact) {
          this.render();
          if (this.sheet.open && this.dialog?.startsWith("sensor-"))
            this.open(this.dialog);
          return;
        }
        if (event && node.textContent !== event.time)
          node.textContent = event.time;
      }
    }
    sensors() {
      const d = this.data,
        rows = d.rows.filter((r) => r.visible);
      if (!rows.length || this.config.show_sensors === false) return "";
      const linked = rows.filter((r) => r.badge);
      const checked = linked.filter((r) => r.badge === "check").length;
      const groups = new Map();
      const indices = new Map(d.rows.map((r, i) => [r, i]));
      for (const r of rows) {
        const area = r.zone || this.t("other");
        if (!groups.has(area)) groups.set(area, []);
        groups.get(area).push(r);
      }
      let summary =
        rows.length +
        (rows.length === 1
          ? this.t("sensorSingular")
          : this.t("sensorPlural")) +
        groups.size +
        (groups.size === 1 ? this.t("areaSingular") : this.t("areaPlural"));
      if (linked.length)
        summary =
          d.active +
          " · " +
          (d.estimate_known
            ? this.t("estimate") +
              (linked.length - checked) +
              "/" +
              linked.length +
              (checked ? " · " + checked + this.t("checkSuffix") : "")
            : this.t("estimateUnavailable"));
      if (
        d.active &&
        !linked.length &&
        ["armed_night", "armed_away", "pending", "triggered"].includes(d.status)
      ) {
        summary = d.active + this.t("noVisibleForProfile");
      }
      let html = `<div class="header"><h3>${this.t("sensors")}</h3><small>${escapeText(summary)}</small></div><ha-card>`;
      for (const [area, list] of groups) {
        html += `<section class="zone"><h3>${escapeText(area)}</h3>`;
        for (const r of list) {
          const motion = r.kind === "motion",
            issue = r.badge === "check",
            on = r.state === "on",
            offline = r.state === "unknown";
          const fg =
            offline || on || r.tamper === "on" || r.tamper === "unknown"
              ? "amber"
              : motion
                ? "blue"
                : "muted";
          const badge = r.badge
            ? `<span class="badge" style="--b:var(--pa-${issue ? "amber" : r.badge === "Night" ? "night" : "away"})">${icon(issue ? "alert-outline" : r.badge === "Night" ? "moon-waning-crescent" : "home-export-outline")}</span>`
            : "";
          const glyph = offline
            ? "wifi-off"
            : motion
              ? "motion-sensor"
              : r.kind === "garage"
                ? "garage"
                : on
                  ? "door-open"
                  : "door-closed";
          const text = r.invalid
            ? this.t("reviewSetup")
            : r.tamper === "unknown"
              ? this.t("tamperNA")
              : r.tamper === "on"
                ? this.t("tampering")
                : this.physical(r);
          const event = this.eventInfo(r);
          const when = event
            ? `<span class="when"><span class="long">${escapeText(event.label)}</span><span class="brief">${escapeText(event.brief)}</span> · <time data-exact="${escapeText(event.exact)}">${escapeText(event.time)}</time></span>`
            : "";
          const line = `<span class="orb">${icon(glyph)}${badge}</span><strong>${escapeText(r.name)}${when}</strong><small>${escapeText(text)}</small>${icon("chevron-right")}`;
          const aria =
            r.name +
            ", " +
            text +
            (event ? ", " + event.label + ", " + event.exact : "") +
            (!r.badge
              ? ""
              : issue
                ? this.t("checkLabel")
                : this.t("estimateLabel"));
          html += `<div style="--fg:var(--pa-${fg})">${button("sensor-" + indices.get(r), line, "item", aria)}</div>`;
        }
        html += "</section>";
      }
      return html + "</ha-card>";
    }
    review(profile) {
      const rows = this.data.rows;
      const check = this.data.checks?.[profile];
      // Missing indices must not produce an all-clear summary.
      let incomplete =
        !Number.isInteger(check?.total) ||
        check.total < 0 ||
        check.total > rows.length;
      const pick = (key) => {
        const indices = check?.[key];
        if (
          !Array.isArray(indices) ||
          indices.some((i) => !Number.isInteger(i) || !rows[i])
        ) {
          incomplete = true;
          return [];
        }
        return indices.map((i) => rows[i]);
      };
      const open = pick("open"),
        unknown = pick("unknown"),
        invalid = pick("invalid");
      // A late tamper signal must remain visible even during a UI refresh.
      const tamper = pick("tamper"),
        unavailable = pick("tamper_unknown");
      for (const row of rows) {
        if (row.profile !== profile && row.profile !== "Night + Away") continue;
        if (row.tamper === "on" && !tamper.includes(row)) tamper.push(row);
        if (row.tamper === "unknown" && !unavailable.includes(row))
          unavailable.push(row);
      }
      const signature = JSON.stringify([
        check,
        ...[open, unknown, invalid, tamper, unavailable].map((list) =>
          list.map((r) => [r.id, r.name, r.zone]),
        ),
      ]);
      return {
        total: check?.total || 0,
        open,
        unknown,
        invalid,
        tamper,
        unavailable,
        signature,
        incomplete,
        blocked: incomplete || unknown.length > 0 || invalid.length > 0,
      };
    }
    open(action, changed = false) {
      this.#pin = "";
      this.dialog = action;
      this.reviewedAt = Date.now();
      const d = this.data,
        T = (key) => this.t(key);
      const info = (key, value) =>
        `<div class="info"><span>${escapeText(key)}</span><strong>${escapeText(value)}</strong></div>`;
      const dismiss = button("cancel", icon("close"), "iconbtn", T("close"));
      let header = "",
        title = "",
        body = "",
        tone = "inherit";
      if (action === "history") {
        title = T("recentActivity");
        body =
          d.events
            .map(([when, status, profile]) =>
              info(when, this.stateName(status, profile)),
            )
            .join("") || "<p>" + T("noActivity") + "</p>";
      } else if (action.startsWith("sensor-")) {
        const r = d.rows[Number(action.slice(7))];
        if (!r || !r.visible) {
          this.close();
          return;
        }
        title = r.name;
        const event = this.eventInfo(r);
        body =
          info(T("area"), r.zone || T("other")) +
          info(T("state"), this.physical(r)) +
          info(
            T(r.kind === "motion" ? "lastMotion" : "lastOpen"),
            event?.exact || "—",
          ) +
          (event ? info(T("source"), event.source) : "") +
          info(T("lastChange"), r.changed || "—") +
          info(
            T("profiles"),
            r.profile === "None" ? T("displayOnly") : r.profile,
          );
        if (r.initial) body += info(T("atArming"), this.physical(r, r.initial));
        if (r.badge)
          body += info(
            T("estimateFor") + d.active,
            !d.estimate_known
              ? T("unavailable")
              : r.badge === "check"
                ? T("toCheck")
                : T("estimatedParticipation"),
          );
        if (/^[0-9]{1,3}([.][0-9]+)?$/.test(r.battery))
          body += info(T("battery"), r.battery + "%");
        if (r.tamper === "unknown")
          body += info(T("tamperSensor"), T("unavailable"));
        if (["on", "off"].includes(r.tamper))
          body += info(
            T("tampering"),
            r.tamper === "on" ? T("detected") : T("none"),
          );
        if (r.badge)
          body +=
            "<p>" +
            (!d.estimate_known ? T("armingNotObserved") : T("estimateHelp")) +
            "</p>";
      } else if (action === "Disarm") {
        title = T("disarm");
        if (!d.enabled) {
          body = "<p>" + T("readOnlyKeypad") + "</p>";
        } else {
          const keys = [
            "1",
            "2",
            "3",
            "4",
            "5",
            "6",
            "7",
            "8",
            "9",
            "clear",
            "0",
            "erase",
          ]
            .map((k) =>
              k === "clear"
                ? button(k, "C", "fn", T("clear"))
                : k === "erase"
                  ? button(k, icon("backspace-outline"), "fn", T("backspace"))
                  : button(k, k),
            )
            .join("");
          tone = "var(--pa-blue)";
          header = `<div class="pinTitle"><h3 id="modal-heading">${T("enterPin")}</h3><div class="dots" role="status" hidden></div>${dismiss}</div>`;
          body = `<div class="keypad">${keys}</div>${button("submit", icon("lock-open-outline") + T("disarm"), "submit")}`;
        }
      } else if (["Night", "Away"].includes(action)) {
        tone = "var(--pa-" + action.toLowerCase() + ")";
        const r = this.review(action);
        title = T(r.blocked ? "armingTitle" : "askArm").replace(
          "{profile}",
          action,
        );
        const symbol =
          action === "Night" ? "moon-waning-crescent" : "home-export-outline";
        let summary = "";
        this.signature = r.signature;
        if (changed) body += "<p role='alert'>" + T("contactsChanged") + "</p>";
        const warn = (items, label) =>
          items.length
            ? `<div class="warn">${icon("alert-outline")}${label}</div>` +
              items.map((item) => info(item.name, item.zone)).join("")
            : "";
        if (r.incomplete)
          body += `<div class="warn">${icon("alert-outline")}${T("reviewSensorConfiguration")}</div>`;
        else body += warn(r.invalid, T("reviewSensorConfiguration"));
        body += warn(r.tamper, T("tamperingDetected"));
        body += warn(r.unavailable, T("tamperSensorUnavailable"));
        const warning =
          r.open.length || r.tamper.length || r.unavailable.length || !r.total;
        if (r.unknown.length)
          body +=
            `<div class="warn">${icon("wifi-off")}${T("unavailableContacts")}</div>` +
            r.unknown.map((item) => info(item.name, item.zone)).join("") +
            `<p>${T("blockedContact")}</p>`;
        if (r.open.length) {
          body +=
            `<div class="warn">${icon("alert-outline")}${r.open.length} ${r.open.length === 1 ? T("openContact") : T("openContacts")}</div>` +
            r.open.map((item) => info(item.name, item.zone)).join("") +
            (r.blocked ? "" : `<p>${T("mayRefuse")}</p>`);
        } else if (!r.blocked && !r.total) {
          body += `<div class="warn">${icon("alert-outline")}${T("noContactChecks")}</div>`;
        } else if (!r.blocked && !warning) {
          const label = T(
            r.total === 1 ? "closedContact" : "closedContacts",
          ).replace("{n}", String(r.total));
          summary = `<div class="summary">${icon("check-circle-outline")}${escapeText(label)}</div>`;
        }
        header = `<div class="review"><span class="orb">${icon(symbol)}</span><div><h3 id="modal-heading">${escapeText(title)}</h3>${summary}</div></div>`;
        if (!d.enabled) body += "<p>" + T("readOnlyStatus") + "</p>";
        if (d.enabled && !r.blocked)
          body += `<div class="actions">${button("cancel", T("cancel"), "cancel")}${button("accept", warning ? T("armAnyway") : T("arm"), warning ? "wide" : "")}</div>`;
        else
          body += `<div class="actions">${button("cancel", T("close"), "cancel only")}</div>`;
      } else return;
      this.sheet.style.setProperty("--tone", tone);
      if (!header)
        header = `<div class="modalTitle"><h3 id="modal-heading">${escapeText(title)}</h3>${dismiss}</div>`;
      this.sheet.innerHTML = header + body;
      if (!this.sheet.open) this.sheet.showModal();
      if (action === "Disarm" && d.enabled) this.drawPin();
      clearTimeout(this.timeout);
      if (["Disarm", "Night", "Away"].includes(action))
        this.timeout = setTimeout(() => this.close(), 30000);
    }
    drawPin() {
      const n = this.#pin.length;
      const dots = this.sheet.querySelector(".dots");
      this.sheet.querySelector("#modal-heading").hidden = n > 0;
      dots.hidden = n === 0;
      dots.innerHTML =
        '<i class="filled"></i>'.repeat(n) +
        "<i></i>".repeat(Math.max(0, 4 - n));
      dots.setAttribute("aria-label", n + this.t("Digits"));
      this.sheet.querySelector(".submit").disabled = n < 4;
    }
    close() {
      clearTimeout(this.timeout);
      this.dialog = "";
      this.#pin = "";
      this.signature = "";
      if (this.sheet.open) this.sheet.close();
      this.sheet.replaceChildren();
    }
    press(key) {
      if (key === "cancel") {
        this.close();
        return;
      }
      if (!this.data || this.offline || !this.online()) return;
      if (!this.dialog) {
        if (
          this.waiting !== undefined &&
          ["Night", "Away", "Disarm"].includes(key)
        )
          return;
        this.open(key);
        return;
      }
      if (this.dialog === "Disarm" && this.data.enabled && key !== "submit") {
        if (key === "erase") this.#pin = this.#pin.slice(0, -1);
        else if (key === "clear") this.#pin = "";
        else if (/^[0-9]$/.test(key) && this.#pin.length < 8) this.#pin += key;
        this.drawPin();
        return;
      }
      if (key === "submit" || key === "accept") this.send();
    }
    stopWaiting() {
      clearTimeout(this.waiting);
      this.waiting = undefined;
    }
    async send() {
      const d = this.data,
        profile = this.dialog;
      if (
        !this.isConnected ||
        this.offline ||
        !this.online() ||
        document.hidden ||
        !d?.enabled ||
        !d.consistent ||
        this.waiting !== undefined ||
        this.current.state !== d.status
      )
        return;
      const age = Date.now() - this.reviewedAt;
      if (age < 0 || age > 30000) {
        this.close();
        return;
      }
      let service, args;
      if (profile === "Disarm") {
        if (!d.active || this.#pin.length < 4 || d.status === "disarming")
          return;
        service = "disarm";
        args = { code: this.#pin, profile: d.active, generation: d.generation };
      } else {
        if (!["Night", "Away"].includes(profile) || d.status !== "disarmed")
          return;
        const r = this.review(profile);
        if (r.blocked || r.signature !== this.signature) {
          this.open(profile, true);
          return;
        }
        service = "arm";
        args = {
          profile,
          generation: d.generation,
          opened: r.open.map((s) => s.id),
          tampered: r.tamper.map((s) => s.id),
          tamper_unknown: r.unavailable.map((s) => s.id),
        };
      }
      args.reviewed_at = Math.floor(this.reviewedAt / 1000);
      this.close();
      const timer = setTimeout(() => {
        this.stopWaiting();
        this.message = this.t("unconfirmed");
        this.render();
      }, 12000);
      this.waiting = timer;
      this.render();
      try {
        await this._hass.callService("protect_alarm", service, args, {
          entity_id: this.config.entity,
        });
      } catch (error) {
        if (this.waiting !== timer) return;
        this.stopWaiting();
        this.message = this.failure(error, service);
        this.render();
      }
    }
    failure(error, service) {
      const reason = String(error?.message || error || "");
      const wait = reason.match(/PA_WAIT_(\d+)/);
      if (wait) return this.t("unconfirmedWait") + wait[1] + " s";
      for (const code of Object.keys(messages.en)) {
        if (code.startsWith("PA_") && reason.includes(code))
          return this.t(code);
      }
      return service === "arm"
        ? this.t("armUnconfirmed")
        : this.t("disarmUnconfirmed");
    }
  }

  class AlarmEditor extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this.shadowRoot.addEventListener("change", (e) => {
        const key = e.target.name;
        const value =
          key === "show_sensors" ? e.target.checked : e.target.value;
        this.config = { ...this.config, [key]: value };
        this.dispatchEvent(
          new CustomEvent("config-changed", {
            detail: { config: this.config },
            bubbles: true,
            composed: true,
          }),
        );
      });
    }
    setConfig(config) {
      this.config = config;
      this.render();
    }
    set hass(v) {
      this._hass = v;
      this.render();
    }
    render() {
      if (!this.config || !this._hass) return;
      const panels = Object.values(this._hass.states).filter(
        (s) =>
          s.attributes?.protect_alarm?.version === 3 &&
          s.entity_id.startsWith("alarm_control_panel."),
      );
      const strings = messages[languageOf(this._hass)];
      const html = `<style>label{display:block;color:var(--primary-text-color);margin:12px 0}select{width:100%;margin-top:5px;border:0;border-bottom:1px solid currentColor;font:inherit;font-size:16px;background:var(--secondary-background-color);padding:11px;color:inherit}</style>
    <label>Protect Alarm<select name="entity"><option value="">${escapeText(strings.selectPanel)}</option>${panels.map((s) => `<option value="${escapeText(s.entity_id)}" ${s.entity_id === this.config.entity ? "selected" : ""}>${escapeText(s.attributes.friendly_name || s.entity_id)}</option>`).join("")}</select></label>
    <label><input name="show_sensors" type="checkbox" ${this.config.show_sensors === false ? "" : "checked"}> ${escapeText(strings.showSensors)}</label>`;
      if (this.last !== html) {
        this.shadowRoot.innerHTML = html;
        this.last = html;
      }
    }
  }
  customElements.define(tag + "-editor", AlarmEditor);
  customElements.define(tag, AlarmCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: tag,
    name: "Protect Alarm",
    description: "Protect Alarm · Night / Away",
    preview: true,
  });
})();
