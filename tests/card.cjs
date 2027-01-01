// Offline browser lab. All HA service calls are intercepted.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const fs = require("node:fs"),
  path = require("node:path");
const source = path.resolve(
  __dirname,
  "../custom_components/protect_alarm/protect-alarm-card.js",
);
const states = require(process.env.PROTECT_FIXTURES || "./states.json");
const panel = "alarm_control_panel.lab_alarm";
const extra = process.env.MDI_DIR;
const icons = extra
  ? Object.assign(
      {},
      ...fs
        .readdirSync(extra)
        .filter((n) => n.endsWith(".json"))
        .map((n) => JSON.parse(fs.readFileSync(path.join(extra, n), "utf8"))),
    )
  : {};
const output = process.env.SHOTS;
async function main() {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM || undefined,
  });
  try {
    const errors = [];
    const page = await browser.newPage({
      offline: true,
      viewport: { width: 390, height: 790 },
      isMobile: true,
      hasTouch: true,
      deviceScaleFactor: 1.6,
    });
    page.setDefaultTimeout(2200);
    page.on("pageerror", (e) => errors.push(String(e)));
    await page.setContent(
      '<meta name="viewport" content="width=device-width, initial-scale=1"><style>body{margin:14px 12px;background:var(--primary-background-color);font-family:Arial,sans-serif;--primary-color:#059ad8;--primary-background-color:#f1f3f6;--primary-text-color:#191d27;--secondary-text-color:#5d6576;--divider-color:#e1e4eb;--ha-card-background:white;color:var(--primary-text-color)}body.dark{--primary-background-color:#111317;--primary-text-color:#f3f5fa;--secondary-text-color:#b7becb;--divider-color:#363941;--ha-card-background:#202329}h2{font-size:20px;margin:0 6px 14px}</style><h2>Sicurezza</h2>',
    );
    await page.evaluate(
      ({ states, panel, icons }) => {
        window.panel = panel;
        window.samples = states;
        window.sent = [];
        customElements.define(
          "ha-card",
          class extends HTMLElement {
            constructor() {
              super();
              this.attachShadow({ mode: "open" }).innerHTML =
                "<style>:host{border:1px solid var(--divider-color)}</style><slot></slot>";
            }
          },
        );
        customElements.define(
          "ha-icon",
          class extends HTMLElement {
            connectedCallback() {
              const id = this.getAttribute("icon").split(":")[1];
              let d = icons[id];
              if (d?.startsWith("@")) d = icons[d.slice(1)];
              if (!d && Object.keys(icons).length)
                throw Error("Missing icon " + id);
              const svg = document.createElementNS(
                "http://www.w3.org/2000/svg",
                "svg",
              );
              const p = document.createElementNS(svg.namespaceURI, "path");
              p.setAttribute("d", d || "M0 0");
              p.setAttribute("fill", "currentColor");
              svg.setAttribute("viewBox", "0 0 24 24");
              svg.style.width = svg.style.height = "var(--mdc-icon-size,24px)";
              svg.append(p);
              this.append(svg);
            }
          },
        );
        window.loadState = (key, dark = true, settings = {}) => {
          const [state, attr] = structuredClone(samples[key]);
          const d = Object.assign(attr, settings);
          document.body.classList.toggle("dark", dark);
          card.hass = {
            language: document.documentElement.lang || "it",
            themes: { darkMode: dark },
            states: {
              [panel]: {
                entity_id: panel,
                state,
                attributes: {
                  friendly_name:
                    document.documentElement.lang === "en"
                      ? "Home alarm"
                      : "Allarme casa",
                  protect_alarm: d,
                },
              },
            },
            callService: async (...a) => {
              sent.push(a);
            },
          };
        };
      },
      { states, panel, icons },
    );
    await page.addScriptTag({ path: source });
    await page.evaluate(() => {
      window.card = document.createElement("protect-alarm-card");
      card.setConfig({ entity: panel });
      document.body.appendChild(card);
    });
    const apply = (name, settings = {}, dark = true) =>
      page.evaluate(([k, o, t]) => loadState(k, t, o), [name, settings, dark]);
    const tap = (key) =>
      page
        .locator('[data-action="' + key + '"]')
        .first()
        .click();
    const see = async (str) =>
      assert(
        (await page.evaluate(() => card.shadowRoot.textContent)).includes(str),
        str,
      );
    const count = () => page.evaluate(() => sent.length);
    const shot = async (n) => {
      if (output)
        await page.screenshot({ path: path.join(output, n + ".png") });
    };
    await apply("night");
    const names = [
      "Porta ingresso",
      "Disimpegno",
      "Laboratorio",
      "Garage",
      "Porta laterale",
      "Basculante",
    ];
    const six = names.map((name, i) => {
      const motion = i > 0 && i < 4;
      return {
        ...states.night[1].rows[motion ? 1 : 0],
        event_at: undefined,
        event_source: undefined,
        name,
        kind: i === 5 ? "garage" : motion ? "motion" : "contact",
        id: "binary_sensor.lab_" + i,
        zone:
          i === 0 ? "Ingresso" : i === 1 ? "Piano superiore" : "Piano terra",
        state: "off",
      };
    });
    const preview = async (rows, dark) => {
      // Keep documentation examples reproducible in every browser time zone.
      const clock = new Date("2026-12-31T22:21:00+01:00");
      await page.clock.setFixedTime(clock);
      const minutes = [51, 2, 18, 1569, 17, null];
      const stamps = ["21:32", "22:20", "22:04", "20:13", "22:05", "20:15"];
      await apply(
        "night",
        {
          time_zone: "Europe/Rome",
          rows: rows.map((row, i) => ({
            ...row,
            changed: (i === 3 ? "30/12 " : "31/12 ") + stamps[i],
            ...(minutes[i] === null
              ? {}
              : {
                  event_at: clock.getTime() / 1000 - 60 * minutes[i],
                  event_source: [1, 3].includes(i) ? "protect" : "ha",
                }),
          })),
        },
        dark,
      );
    };
    for (const width of [320, 390, 430]) {
      await page.setViewportSize({ width, height: width === 320 ? 570 : 780 });
      for (const dark of [true, false]) {
        await preview(six, dark);
        await see("2 min fa");
        await see("ieri 20:12");
        assert.equal(await page.locator(".when").count(), 5);
        await see("Stima 3/3");
        assert(
          await page.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth,
          ),
        );
        if (width === 390) await shot(dark ? "Sensori" : "Sensori-chiaro");
        await tap("Disarm");
        assert.equal(await page.locator("dialog[open]").count(), 1);
        const dialog = page.locator("dialog[open]");
        assert.doesNotMatch(await dialog.innerText(), /Night|Away/);
        assert.equal(
          await dialog.locator("h3").innerText(),
          "Inserisci il PIN",
        );
        assert.equal(
          await dialog
            .locator(".keypad button")
            .first()
            .evaluate((b) => b.offsetHeight),
          64,
        );
        assert(
          await dialog.evaluate(
            (el) =>
              el.scrollWidth <= el.clientWidth &&
              el.scrollHeight <= el.clientHeight,
          ),
        );
        if (width === 390 && dark) await shot("Tastierino");
        await tap("1");
        await tap("2");
        assert(await dialog.locator("h3").isHidden());
        assert(await dialog.locator(".submit").isDisabled());
        await tap("erase");
        assert.equal(await dialog.locator(".dots .filled").count(), 1);
        await tap("clear");
        assert(await dialog.locator("h3").isVisible());
        await tap("cancel");
        await tap("sensor-4");
        await see("Abilitazione stimata");
        await tap("cancel");
        await tap("history");
        await tap("cancel");
      }
    }
    assert.equal(await count(), 0);
    await page.setViewportSize({ width: 390, height: 780 });
    await page.clock.setFixedTime(new Date());
    const warnings = {
      checks: {
        Night: {
          total: 3,
          open: [0, 4],
          unknown: [],
          invalid: [],
          tamper: [],
          tamper_unknown: [],
        },
      },
      rows: six.map((r, i) => ({
        ...r,
        badge: "",
        initial: "",
        state: [0, 4].includes(i) ? "on" : "off",
      })),
    };
    await apply("off", warnings);
    await tap("Night");
    await see("2 contatti aperti");
    await shot("Aperture");
    await tap("cancel");
    const closed = structuredClone(warnings);
    closed.checks.Night.open = [];
    closed.rows.forEach((row) => (row.state = "off"));
    await apply("off", closed);
    await tap("Night");
    assert.equal(
      await page.locator(".summary").textContent(),
      "3 contatti chiusi",
    );
    await shot("Sintesi");
    await tap("cancel");
    await apply("off");
    await tap("Night");
    assert.equal(
      await page.locator(".summary").textContent(),
      "1 contatto chiuso",
    );
    await apply("open");
    assert.equal(await page.locator(".summary").count(), 0);
    await see("Ricontrolla");
    await see("Protect potrebbe rifiutare");
    await tap("accept");
    const review = await page.evaluate(() => sent[0]);
    assert(Math.abs(Date.now() / 1000 - review[2].reviewed_at) < 10);
    assert.deepEqual(review, [
      "protect_alarm",
      "arm",
      {
        profile: "Night",
        generation: states.open[1].generation,
        opened: ["binary_sensor.entry"],
        tampered: [],
        tamper_unknown: [],
        reviewed_at: review[2].reviewed_at,
      },
      { entity_id: panel },
    ]);
    await apply("closedLater");
    await tap("sensor-0");
    await see("Da verificare");
    await see("Aperta");
    await tap("cancel");
    await tap("Disarm");
    await tap("0");
    await tap("1");
    await apply("away");
    assert.equal(await page.locator("dialog[open]").count(), 0);
    await tap("Disarm");
    for (const key of ["0", "1", "8", "5"]) await tap(key);
    await tap("submit");
    const disarm = await page.evaluate(() => sent[1]);
    assert(Math.abs(Date.now() / 1000 - disarm[2].reviewed_at) < 10);
    assert.deepEqual(disarm, [
      "protect_alarm",
      "disarm",
      {
        code: "0185",
        profile: "Away",
        generation: states.away[1].generation,
        reviewed_at: disarm[2].reviewed_at,
      },
      { entity_id: panel },
    ]);
    await apply("unknown");
    await tap("Away");
    assert.equal(await page.locator('[data-action="accept"]').count(), 0);
    await tap("cancel");
    await apply("triggered");
    await see("Allarme Night scattato");
    await apply("conflict");
    assert.equal(await page.locator('[data-action="Disarm"]').count(), 0);
    await apply("night", { enabled: 0 });
    await tap("Disarm");
    assert.equal(await page.locator(".keypad").count(), 0);
    await tap("cancel");
    await apply("off", {
      rows: [
        { ...six[0], name: "<img onerror=alert(1)>", zone: "<b>test</b>" },
      ],
    });
    assert.equal(await page.locator("img").count(), 0);
    await see("<img onerror=alert(1)>");
    assert.equal(await count(), 2);
    await page.evaluate(() => {
      document.documentElement.lang = "en";
      document.querySelector("h2").textContent = "Security";
    });
    const english = (rows) =>
      rows.map((row, i) => ({
        ...row,
        zone: i === 0 ? "Entrance" : i === 1 ? "Upstairs" : "Ground floor",
        name: [
          "Front door",
          "Landing",
          "Workshop",
          "Garage",
          "Side door",
          "Garage door",
        ][i],
      }));
    await preview(english(six), true);
    await see("Last motion");
    await see("2 min ago");
    await shot("sensors-en");
    await tap("Disarm");
    await shot("keypad-en");
    await tap("cancel");
    await apply("off", { ...warnings, rows: english(warnings.rows) });
    await tap("Night");
    await shot("open-en");
    await tap("cancel");
    await apply("off", { ...closed, rows: english(closed.rows) });
    await tap("Night");
    assert.equal(
      await page.locator(".summary").textContent(),
      "3 contacts closed",
    );
    await shot("summary-en");
    await tap("cancel");
    assert.equal(await count(), 2);
    assert.deepEqual(errors, []);
    console.log(
      "OK, HA mobile preview at 320/390/430, both themes, keypad, open contacts, stale state, service payloads and blocked commands",
    );
  } finally {
    await browser.close();
  }
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
