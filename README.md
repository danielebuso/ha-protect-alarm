<!-- ha-marketplace:exclude-start -->
<h1 align="center">
  <img src="custom_components/protect_alarm/brand/icon.png" width="72" height="72" alt=""><br>
  Protect Alarm for Home Assistant
</h1>
<!-- ha-marketplace:exclude-end -->

<p align="center">See which doors and windows are open before you arm UniFi Protect.</p>

<!-- ha-marketplace:exclude-start -->
<p align="center">
  <a href="https://github.com/danielebuso/ha-protect-alarm/actions/workflows/checks.yml"><img src="https://github.com/danielebuso/ha-protect-alarm/actions/workflows/checks.yml/badge.svg?branch=main&amp;event=push" alt="Build and tests"></a>
  &nbsp;·&nbsp; <a href="docs/it.md">Italiano</a>
  &nbsp;·&nbsp; <a href="https://github.com/danielebuso/kiosk-satellite-protect-alarm">Kiosk Satellite</a>
  &nbsp;·&nbsp; <a href="dev/README.md">Development</a>
</p>
<!-- ha-marketplace:exclude-end -->

Arm Night or Away, check sensors and disarm with a PIN from one dashboard card. Kiosk is optional.

<p align="center">
  <img src="docs/media/sensors-en.png" width="30%" alt="Sensors by area with Night armed">
  <img src="docs/media/open-en.png" width="30%" alt="Confirmation showing two open doors">
  <img src="docs/media/keypad-en.png" width="30%" alt="PIN keypad for disarming">
</p>

## Before you arm

Left the kitchen window open? If it’s part of **Night**, tapping Night shows the window and its area. You can close it or confirm that you want to proceed. Protect may still refuse to arm.

An unavailable contact blocks arming the profile that uses it. For example, if the garage door is only part of **Away**, you can still arm Night.

When you get home, tap **Disarm** and enter your PIN. The PIN applies only to this panel. Users who can control the original Protect profiles keep that access.

## Install

You need Home Assistant 2026.12.3 or later and two alarm profiles from the same recorder in the official UniFi Protect integration.

1. [Open Protect Alarm in the Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=danielebuso&repository=ha-protect-alarm&category=integration), add it as an **Integration**, install it and restart Home Assistant. You can also paste `https://github.com/danielebuso/ha-protect-alarm` into **Settings → Marketplace → Add from link**.
2. Go to **Settings → Devices & services → Add integration → Protect Alarm**. Choose the Night and Away profiles and set a 4–8 digit PIN. Leave commands off for the first check.
3. Review the suggested sensors and the contact count for each profile. Home Assistant creates one panel for the two profiles you selected. Other profiles on the recorder keep working independently.

**Manual installation** · Download `ha-protect-alarm-<version>.zip` from [Releases](https://github.com/danielebuso/ha-protect-alarm/releases), extract it into your configuration directory and restart Home Assistant.

## Set up the sensors

The panel supports up to 32 contacts and motion sensors. New suggestions start in **Display only**. Match the assignments to your existing Protect rules. For example, a front door might belong to both profiles and a hallway motion sensor only to Away. Motion alone won’t prompt you to confirm.

Leave the zone blank to use the Home Assistant area, or group several rooms under a name like *Ground floor*. Hidden contacts still count in the checks. Once you’ve checked both profiles, use **Reconfigure** to enable commands.

## Add the card

Edit your dashboard, add **Protect Alarm** and select the new panel. The integration includes the card and its visual editor. You can set it up without YAML.

For a compact home screen, turn off **Show sensors by area**. Add the card again on a security dashboard and leave that option on. Both cards use the same PIN, sensor assignments and checks.

<p align="center">
  <img src="docs/media/desktop-editor-en.png" width="856" alt="Desktop card editor with Show sensors by area turned off and a preview of the Night and Away controls">
</p>

## Check a sensor after arming

The second line shows the **last motion** or **last opening** when known. A hallway can read *Idle* now and still show *Last motion · 2 min ago*. Tap the row for the exact time, its source and the last state change.

The same view compares the sensor’s current state with its state at arming. Tap the clock to see up to five recent alarm changes observed by the panel.

<p align="center">
  <img src="docs/media/desktop-sensor-en.png" width="48%" alt="Side door closed now but open when Night was armed">
  <img src="docs/media/desktop-activity-en.png" width="48%" alt="Recent activity showing Night armed at 22:04">
</p>

The side door opened at 22:02. **Night** was armed at 22:04 and the door closed at 22:07. Its state now reads **Closed**, but the triangle still says **To check**. The moon and house badges **estimate** which sensors were active at arming. Check Protect for actual exclusions.

*Phone and desktop screenshots use simulated devices.*

[Warnings, permissions and rollback](docs/guide.md) · [Report a problem](https://github.com/danielebuso/ha-protect-alarm/issues/new/choose) · [MIT](LICENSE)
