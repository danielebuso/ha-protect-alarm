# Using Protect Alarm

[Setup](../README.md) · [Italiano](guide-it.md)

## Choose your profiles

Use the official UniFi Protect integration. Choose two separate alarm panels on the same recorder. Each source should report `armed_away` when that profile is active. The shared panel reports only the two profiles you chose. A disarmed panel says nothing about other profiles.

You can use the phone card on its own. If you also use Kiosk, pair HA 0.2.0b1 with plugin 0.4.0-beta.1. Both use panel data version 3.

## Configure sensors

1. Check the suggested sensors. New sensors start in display-only mode. Assign Night, Away or both according to your Protect rules. HA supports up to 32 registered contacts and motion sensors.
2. Keep the zone blank to follow the entity or device area. Give several sensors the same zone to group them together. Hiding a contact only hides its row in the overview.
3. Check both contact counts. Enabling commands for a profile without contact checks requires explicit confirmation. Start with commands disabled and compare both profiles against Protect.

The card loads automatically. To configure it in YAML, replace the example ID with your shared panel.

```yaml
type: custom:protect-alarm-card
entity: alarm_control_panel.home_alarm
show_sensors: true
```

## Last motion and last opening

Protect Alarm uses **Last motion detected** from the same UniFi Protect device when available. That timestamp sensor is disabled by default. You can enable it on the device page in Home Assistant. The panel leaves entity settings unchanged.

For contacts and for motion sensors without that timestamp, the panel tracks changes from `off` to `on`. A return to idle, a closure or a change from unavailable to on does not start a new event. Repeated movements while the sensor stays on may only count once. Protect’s `last_open` field can represent a change of state, so it is not used as proof of an opening.

On startup the panel can recover up to seven days of recorded changes for visible sensors. If Recorder is off or excludes the sensor, live events still work. Times use the Home Assistant time zone. Tap a row to compare the event with the last state change. An empty second line means there is no reliable event time.

## What the warnings mean

- **Open door or window** — Check the name and zone before confirming. Protect may refuse to arm.
- **Tamper alert** — A triggered or unavailable tamper channel needs confirmation, even when the contact is closed.
- **Missing contact or invalid assignment** — Arming that profile is blocked. Use **Reconfigure** to remove or replace a missing sensor. Review its assignments after replacement.
- **Unknown result** — Check the recorder before trying again. Requests are never retried automatically.

The moon or house badge is an estimate based on sensor status when HA observed arming. A warning triangle marks uncertainty. A later change updates the live state independently. If HA starts or reloads during an armed cycle, the estimate stays unavailable until a new cycle. The integration does not retrieve actual exclusions from Protect.

## Access and PIN

Only enable control after checking permissions. The panel forwards the caller’s HA context. Users who can control the underlying profiles retain that access. Anyone with panel read access can see hidden sensor data in its attributes.

The PIN protects disarming through the shared panel. Leave any default HA code blank. HA stores a salted verifier and pauses verification for one minute after five failed attempts. The PIN travels in an HA service call, so authorized event listeners may see it. Use a protected connection and avoid recording service payloads. The panel does not forward the PIN to Protect.

The cards ask HA to recheck warnings and panel state before sending a command. A review lasts 30 seconds. Keep both clocks synchronized. Native HA services have no confirmation dialog and reject arming with outstanding warnings. Keep the original controls accessible if either profile stops reporting.

## Update or roll back

Back up HA first. Disable control in Kiosk and HA, replace the entire `custom_components/protect_alarm` folder and restart HA. Refresh the dashboard and review assignments. If the panel ID changed, select it again. To roll back, restore the previous component folder, matching HA backup and matching Kiosk plugin. To uninstall, remove the cards and integration entry, remove the component folder and restart HA.
