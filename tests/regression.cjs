// Run with node --test tests/regression.cjs. No requests leave Chromium.
const { before, after, test } = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright-core");
const root = process.env.PROTECT_ALARM_SRC || path.resolve(__dirname, "..");
const states = require(
  process.env.PROTECT_FIXTURES || path.resolve(root, "tests/states.json"),
);
let browser;
before(async () => {
  browser = await chromium.launch({
    executablePath: process.env.CHROMIUM || undefined,
  });
});
after(async () => {
  await browser?.close();
});

async function view(t, sample) {
  const page = await browser.newPage({
    offline: true,
    viewport: { width: 390, height: 790 },
  });
  t.after(() => page.close());
  await page.setContent('<html lang="it"><body></body></html>');
  await page.addScriptTag({
    path: path.join(
      root,
      "custom_components/protect_alarm/protect-alarm-card.js",
    ),
  });
  await page.evaluate(([state, data]) => {
    const entity = "alarm_control_panel.lab_alarm";
    window.calls = 0;
    window.card = document.createElement("protect-alarm-card");
    card.setConfig({ entity });
    document.body.appendChild(card);
    window.hass = {
      connected: true,
      connection: { connected: true },
      language: "it",
      states: {
        [entity]: {
          entity_id: entity,
          state,
          attributes: { protect_alarm: data },
        },
      },
      callService: async () => {
        window.calls++;
      },
    };
    card.hass = hass;
  }, sample);
  return page;
}
const tap = (page, action) =>
  page
    .locator('[data-action="' + action + '"]')
    .first()
    .click({ timeout: 2500 });
test("A missing contact cannot appear as a successful review", async (t) => {
  const sample = structuredClone(states.off);
  sample[1].checks.Night.open = [sample[1].rows.length];
  const p = await view(t, sample);
  await tap(p, "Night");
  assert.equal(await p.locator(".summary, [data-action=accept]").count(), 0);
  assert.match(
    await p.locator("dialog").innerText(),
    /Sensori da riconfigurare/,
  );
});

test("Only a clean non-empty review gets a check mark", async (t) => {
  const empty = structuredClone(states.off);
  empty[1].checks.Night.total = 0;
  for (const sample of [
    empty,
    states.tamper,
    states.noTamperData,
    states.open,
    states.unknown,
  ]) {
    const p = await view(t, sample);
    await tap(p, "Night");
    assert.equal(await p.locator(".summary").count(), 0);
    if (sample === states.unknown) {
      assert.equal(await p.locator("[data-action=accept]").count(), 0);
      assert.match(
        await p.locator("dialog").innerText(),
        /Inserimento bloccato/,
      );
    } else {
      assert.equal(
        await p.locator("[data-action=accept]").innerText(),
        "Inserisci comunque",
      );
    }
    await tap(p, "cancel");
    assert.equal(await p.evaluate(() => calls), 0);
  }
});

test("The compact keypad keeps digits masked and requires explicit confirmation", async (t) => {
  const p = await view(t, states.away);
  await tap(p, "Disarm");
  const submit = p.locator(".submit");
  for (let n = 1; n <= 9; n++) {
    await tap(p, "7");
    assert.equal(await submit.isEnabled(), n >= 4);
    assert.equal(await p.locator(".dots .filled").count(), Math.min(n, 8));
  }
  assert.doesNotMatch(await p.locator("dialog").innerText(), /777|Night|Away/);
  await tap(p, "cancel");
  await tap(p, "Disarm");
  assert(await submit.isDisabled());
  assert(await p.locator(".dots").isHidden());
  assert.equal(await p.evaluate(() => calls), 0);
});

test("Disconnect invalidates an open confirmation", async (t) => {
  const p = await view(t, states.off);
  await tap(p, "Night");
  await p.evaluate(() => {
    card.hass = { ...hass, connected: false, connection: { connected: false } };
  });
  if (await p.locator("dialog[open] [data-action=accept]:enabled").count())
    await tap(p, "accept");
  assert.equal(
    await p.evaluate(() => calls),
    0,
    "The offline card asked HA to send a command",
  );
});
test("Reattaching a waiting card eventually shows a retry or the outcome", async (t) => {
  const p = await view(t, states.off);
  await tap(p, "Night");
  await tap(p, "accept");
  assert.equal(await p.evaluate(() => calls), 1);
  await p.evaluate(() => {
    card.remove();
    document.body.appendChild(card);
    card.hass = hass;
  });
  await p.waitForFunction(
    () =>
      !card.shadowRoot
        .querySelector(".status")
        ?.textContent.includes("Attendo conferma"),
    null,
    { timeout: 13500 },
  );
  assert.equal(await p.locator("[data-action=Night]").count(), 1);
});
test("The review warns if a closed contact reports tampering", async (t) => {
  const sample = structuredClone(states.off);
  sample[1].rows[0].tamper = "on";
  const p = await view(t, sample);
  await tap(p, "Night");
  assert.match(await p.locator("dialog").innerText(), /manomissione/i);
});
test("An unavailable contact cannot be approved", async (t) => {
  const p = await view(t, states.unknown);
  await tap(p, "Night");
  assert.equal(await p.locator("dialog[open]").count(), 1);
  assert.equal(await p.locator("[data-action=accept]:enabled").count(), 0);
  assert.equal(await p.evaluate(() => calls), 0);
});

test("An incompatible panel stays read only", async (t) => {
  const sample = structuredClone(states.off);
  sample[1].version = 2;
  const p = await view(t, sample);
  assert.equal(await p.locator('[data-action="Night"]').count(), 0);
  assert.equal(await p.evaluate(() => calls), 0);
});
test("A review is redrawn when tamper changes", async (t) => {
  const p = await view(t, states.off);
  await tap(p, "Night");
  await p.evaluate((sample) => {
    const id = Object.keys(hass.states)[0];
    const current = hass.states[id];
    hass.states[id] = { ...current, attributes: { protect_alarm: sample[1] } };
    card.hass = hass;
    window.sent = null;
    hass.callService = async (domain, name, data) => {
      window.sent = data;
    };
  }, states.tamper);
  assert.match(await p.locator("dialog").innerText(), /Manomissione/);
  await tap(p, "accept");
  assert.deepEqual(await p.evaluate(() => window.sent.tampered), [
    "binary_sensor.entry",
  ]);
});
test("32 sensor redraws retain focus and fit a phone", async (t) => {
  const sample = structuredClone(states.off);
  sample[1].rows = Array.from({ length: 32 }, (_, i) => ({
    ...sample[1].rows[0],
    name: "Finestra " + i,
    id: "binary_sensor.c" + i,
  }));
  const p = await view(t, sample);
  const metrics = await p.evaluate(() => {
    const current = Object.values(hass.states)[0];
    card.shadowRoot.querySelector('[data-action="sensor-12"]').focus();
    const start = performance.now();
    for (let i = 0; i < 32; i++) {
      hass.states[current.entity_id] = { ...current };
      card.hass = hass;
    }
    return {
      duration: performance.now() - start,
      focus: card.shadowRoot.activeElement?.dataset.action,
      fits: document.documentElement.scrollWidth <= innerWidth,
    };
  });
  assert.equal(metrics.focus, "sensor-12");
  assert(metrics.fits);
  console.log("32 redraws on Chromium (ms)", metrics.duration.toFixed(1));
});
test("Clock expiry and connection loss clear the keypad", async (t) => {
  const p = await view(t, states.night);
  await tap(p, "Disarm");
  await tap(p, "1");
  await p.evaluate(() => {
    card.hass = { ...hass, connected: false };
  });
  assert.equal(await p.locator("dialog[open]").count(), 0);
  await p.evaluate(() => {
    hass.states[Object.keys(hass.states)[0]] = {
      ...Object.values(hass.states)[0],
    };
    card.hass = hass;
  });
  await tap(p, "Disarm");
  for (const key of ["1", "2", "3", "4"]) await tap(p, key);
  await p.evaluate(() => (card.reviewedAt -= 31000));
  await tap(p, "submit");
  assert.equal(await p.evaluate(() => calls), 0);
});

test("An activation and a return to idle have different times", async (t) => {
  const sample = structuredClone(states.night);
  const panel = sample[1];
  panel.time_zone = "Europe/Rome";
  const [door, pir] = panel.rows;
  const stamp = Date.parse("2026-12-31T22:19:00+01:00") / 1000;
  Object.assign(pir, {
    event_at: stamp,
    event_source: "protect",
    changed: "31/12 22:20",
  });
  Object.assign(door, { event_at: stamp, event_source: "protect" });
  const p = await view(t, sample);
  // A phone can lag behind HA. The event must appear even if HA stays idle.
  await p.clock.setFixedTime(new Date((stamp - 2) * 1000));
  await p.evaluate(() => card.render());
  assert.equal(await p.locator(".when").count(), 0);
  await p.clock.setFixedTime(new Date((stamp + 120) * 1000));
  await p.evaluate(() => card.updateTimes());
  assert.equal(
    await p.locator(".when").count(),
    1,
    "a contact change is not an opening",
  );
  assert.equal(await p.locator(".when time").innerText(), "2 min fa");
  await tap(p, "sensor-1");
  const modal = p.locator("dialog");
  assert.match(await modal.innerText(), /oggi 22:19/);
  assert.match(await modal.innerText(), /UniFi Protect/);
  assert.match(await modal.innerText(), /31\/12 22:20/);
  await p.clock.setFixedTime(new Date((stamp + 86400) * 1000));
  await p.evaluate(() => card.updateTimes());
  assert.equal(await p.locator(".when time").innerText(), "ieri 22:19");
  assert.match(await modal.innerText(), /ieri 22:19/);
  assert.match(
    await p.locator('[data-action="sensor-1"]').getAttribute("aria-label"),
    /ieri 22:19/,
  );
  await tap(p, "cancel");
  await p.evaluate(() => {
    const panel = structuredClone(hass.states[card.config.entity]);
    const [door, pir] = panel.attributes.protect_alarm.rows;
    door.event_source = "ha";
    pir.event_at = Number.MAX_SAFE_INTEGER;
    card.hass = {
      ...hass,
      states: { [card.config.entity]: panel },
      language: "xx",
    };
  });
  assert.equal(await p.locator(".when").count(), 1);
  assert.match(
    await p.locator(".when").innerText(),
    /Last opened · yesterday 22:19/,
  );
  await tap(p, "sensor-0");
  assert.match(await modal.innerText(), /Home Assistant/);
  await tap(p, "cancel");
  assert.equal(await p.evaluate(() => calls), 0);
});
