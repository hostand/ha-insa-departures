<p align="center">
  <img src="images/icon.png" alt="INSA" width="128">
</p>

<h1 align="center">INSA Departures for Home Assistant</h1>

<p align="center">
  Live bus, tram and train departures for any stop in Saxony-Anhalt, straight from the INSA journey planner.
</p>

<p align="center">
  <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS Custom"></a>
  <a href="https://github.com/hostand/ha-insa-departures/actions/workflows/validate.yml"><img src="https://github.com/hostand/ha-insa-departures/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="https://github.com/hostand/ha-insa-departures/releases"><img src="https://img.shields.io/github/v/release/hostand/ha-insa-departures?color=db007a" alt="Release"></a>
  <img src="https://img.shields.io/badge/Home%20Assistant-2024.12%2B-blue.svg" alt="Home Assistant 2024.12+">
  <img src="https://img.shields.io/badge/languages-EN%20%7C%20DE%20%7C%20PT--BR-4a5155.svg" alt="Languages">
</p>

---

## What it does

**INSA** (*Informationssystem Nahverkehr Sachsen-Anhalt*) is the public transport journey planner of Saxony-Anhalt, run by
**NASA GmbH** (*Nahverkehrsservice Sachsen-Anhalt*) together with the MDV and the local transport companies. It knows every bus,
tram, S-Bahn and regional train in the state, with real-time data where the operator provides it.

This integration asks INSA for the departure board of the stops you choose and turns each one into a Home Assistant sensor:
**when the next bus or train leaves**, which line, where to, from which platform, whether it is late or cancelled, plus the list of
the following departures. Use it for a "leave now" notification, a dashboard tile, or an automation that wakes you up only when
your bus is on time.

- 🔎 **Any stop, by name**: type a name, pick it from the list. Bus stops, tram stops and railway stations all work.
- 🚌 **Every mode**: bus, tram, S-Bahn, RE/RB and long-distance trains that stop in Saxony-Anhalt.
- ⏱️ **Real-time aware**: the sensor follows the expected time when INSA has live data, and reports the delay in minutes.
- 🚫 **Cancellations**: cancelled departures are flagged, and the sensor skips them.
- 🎯 **Filters**: only certain lines, only one direction, and a walking time so you never see a bus you can no longer catch.
- 🌍 **Translated**: English, German and Brazilian Portuguese.
- 🪶 **Lightweight**: no extra Python packages; one small request per stop every two minutes (configurable).

## Installation

### HACS (recommended)

[![Open your Home Assistant instance and open this repository inside HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=hostand&repository=ha-insa-departures&category=integration)

Or by hand:

1. In HACS, open the menu (⋮) → **Custom repositories**.
2. Add `https://github.com/hostand/ha-insa-departures` with the type **Integration**.
3. Search for **INSA Departures**, download it, and restart Home Assistant.

### Manual

1. Copy the folder `custom_components/insa_departures` into the `custom_components` folder of your Home Assistant configuration
   (create it if it does not exist).
2. Restart Home Assistant.

## Setup

1. Go to **Settings → Devices & services → Add integration** and choose **INSA Departures**, or use this button:

   [![Open your Home Assistant instance and start setting up INSA Departures.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=insa_departures)

2. Type the name of the stop, for example `Gatersleben Institut` or `Magdeburg Hbf`.
3. Pick the right stop from the list of matches.

That's it: a device named after the stop appears, with its **Next departure** sensor. Add the integration again for every other stop
you want to follow.

### Options

Open the integration and press **Configure** to fine-tune a stop:

| Option | What it does | Default |
| --- | --- | --- |
| Only these lines | Comma-separated line numbers, e.g. `235, 145` or `RE4`. Empty keeps every line. | every line |
| Only towards | Part of the destination name, e.g. `Quedlinburg`. Empty keeps every direction. | every direction |
| Departures to keep | How many upcoming departures go into the sensor's attributes. | 10 |
| Walking time to the stop | Departures leaving sooner than this are left out. | 0 min |
| Refresh every | How often INSA is asked. | 120 s |

## The sensor

`sensor.<stop>_next_departure` has the device class **timestamp**: its state is the time the next departure that is not cancelled
leaves, real-time when known. Home Assistant shows it as "in 7 minutes" in the UI.

Its icon follows the next departure: 🚆 `mdi:train` for trains (ICE, IC, RE, RB, S-Bahn), 🚌 `mdi:bus` for buses (also on-demand
*Rufbus*), 🚋 `mdi:tram` for trams, and `mdi:bus-stop` when nothing leaves in the next 12 hours.

| Attribute | Example | Meaning |
| --- | --- | --- |
| `stop` | `Gatersleben, Institut` | The stop of this sensor |
| `line` | `235` | Line of the next departure |
| `name` | `Bus 235` | Line as INSA writes it |
| `mode` | `bus` | `train`, `bus`, `tram` or `other` |
| `direction` | `Quedlinburg` | Destination |
| `platform` | `1` | Platform / bay (*Steig*, *Gleis*) |
| `delay` | `3` | Minutes late (`null` when there is no real-time data) |
| `scheduled` | `2026-12-01T06:28:00+01:00` | Timetable time |
| `from_stop` | `Gatersleben, Bahnhof (Bus)` | Set when the departure leaves from a nearby stop instead |
| `departures` | list | The next departures, each with `scheduled`, `expected`, `delay`, `line`, `name`, `product`, `mode`, `direction`, `platform`, `cancelled`, `from_stop` |

## Examples

**Minutes until the next bus** (template sensor):

```yaml
template:
  - sensor:
      - name: "Bus in"
        unit_of_measurement: "min"
        state: >
          {% set t = states('sensor.gatersleben_institut_next_departure') %}
          {{ ((as_timestamp(t) - as_timestamp(now())) / 60) | round(0) if t not in ['unknown', 'unavailable'] else none }}
```

**Tell me when it is time to leave** (automation):

```yaml
automation:
  - alias: "Leave for the bus"
    triggers:
      - trigger: template
        value_template: >
          {{ as_timestamp(states('sensor.gatersleben_institut_next_departure'), 0) - as_timestamp(now()) < 8 * 60 }}
    actions:
      - action: notify.mobile_app_my_phone
        data:
          message: >
            {{ state_attr('sensor.gatersleben_institut_next_departure', 'name') }} to
            {{ state_attr('sensor.gatersleben_institut_next_departure', 'direction') }} leaves at
            {{ as_timestamp(states('sensor.gatersleben_institut_next_departure')) | timestamp_custom('%H:%M') }}.
```

**A departure board on the dashboard** (Markdown card):

```yaml
type: markdown
content: >
  | | Line | To | |
  |---|---|---|---|
  {% for d in state_attr('sensor.gatersleben_institut_next_departure', 'departures') %}
  | {{ as_timestamp(d.expected) | timestamp_custom('%H:%M') }} | {{ d.name }} | {{ d.direction }} |
  {%- if d.cancelled %} ❌ {% elif d.delay %} +{{ d.delay }} {% endif %} |
  {% endfor %}
```

## How it works

INSA runs on **HAFAS**, the same timetable system as Deutsche Bahn. The integration talks to INSA's public HAFAS endpoint
(`reiseauskunft.insa.de`) the way the INSA website and apps do: a *LocMatch* request to find stops by name, and a *StationBoard*
request for the departures of the chosen stop. It asks for the next 12 hours, so the sensor still shows the first bus of the morning
late at night. Nothing is scraped from web pages, and no account or API key is needed.

## Good to know

- Real-time data depends on the operator. Many regional buses only publish the timetable, in which case `delay` stays `null`.
- Stop and destination names come from INSA and are always in German.
- This is an unofficial project, not affiliated with or endorsed by NASA GmbH, INSA or the MDV. The INSA name and logo belong to
  their owners. INSA can change its interface at any time; if the sensor stops updating, please [open an issue](https://github.com/hostand/ha-insa-departures/issues).

## Credits

Timetable and real-time data: [INSA – Fahrplanauskunft Sachsen-Anhalt](https://www.insa.de/fahrplanauskunft/insa-fahrplanauskunft),
NASA GmbH.

## License

[MIT](https://github.com/hostand/ha-insa-departures/blob/main/LICENSE)
