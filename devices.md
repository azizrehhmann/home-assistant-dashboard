# Device Inventory

Confirmed with Aziz on 2026-11-21. Each physical device listed once (many also appear in Alexa via the IKEA skill).

**Platform:** Home Assistant on HA Green/Yellow · **Thread:** network "tado-5ba4", border routers = SONOFF Dongle Max (USB on the HA Green, OpenThread Border Router app) + tado Internet Bridge X. All IKEA devices are paired straight to HA over Matter. DIRIGERA removed 2026-11-24 (failover tested with the Sonoff alone)

| Room | Device | Ecosystem → HA integration |
|---|---|---|
| Bedroom | Bedroom light (ceiling) | IKEA → Matter |
| Bedroom | Bedside Lamp, Bedside Lamp 2 | IKEA → Matter |
| Bedroom | BILRESA dual button, BILRESA scroll wheel | IKEA → Matter (event entities) |
| Bedroom | BILRESA dual button, right side of the bed (Hatice), paired 2026-12-12 | IKEA → Matter (`event.bedroom_bilresa_dual_button_bedroom_right_button_1` / `_2`); mirrors the left button |
| Living | Living room light 1 + 2 (Alexa group "Living Room Ceiling") | IKEA → Matter |
| Living | BILRESA scroll wheel | IKEA → Matter |
| Living | BILRESA dual button by the sofa, paired 2026-12-12 | IKEA → Matter (`event.living_room_bilresa_dual_button_living_room_button_1` / `_2`) |
| Living | Balcony door sensor (Alexa: "Living room door sensor") | IKEA → Matter |
| Living | ALPSTUGA air quality monitor — online (Matter over Thread) | IKEA → Matter |
| Living | Living room lamp | Wi-Fi (Tuya or Tapo) |
| Living | TV lights — Govee DreamView T1 (H6199) behind TV, in the "Living room lights" group | Govee Cloud (custom integration `lasswellt/govee-homeassistant`, API key in `~/.config/govee-key`); Govee lights local is installed for when LAN Control is enabled |
| Unassigned | Govee fan (H7101) | Govee Cloud (`fan.govee_fan`); offline in Govee's cloud on 2026-11-26 |
| Kitchen, Bathroom | Govee thermometers (H5075) | Govee Cloud entities exist but stay unavailable: Bluetooth-only; needs a Bluetooth adapter on the HA Green (`govee_ble`) or a Govee gateway |
| Living | Hisense TV (VIDAA OS) | Controlled via Alexa (`alexa_devices.send_text_command` on the living-room Echo): off/volume work; power-**on** needs the TV's Quick Start / network-standby setting, else an IR blaster. VIDAA integration needs Hisense's client cert (TV rejects any other), so not pursued. |
| Living | Philips soundbar HTL3320/10 ("Living Room Play-Fi") | TBC: Play-Fi / DLNA / Alexa; Bluetooth fallback |
| Living | Echo Dot | Alexa Devices |
| Kitchen | Kitchen ceiling light | IKEA → Matter |
| Kitchen | MYGGSPRAY motion sensor | IKEA → Matter |
| Kitchen | Rice cooker plug | Wi-Fi (Tuya or Tapo) |
| Kitchen | Siemens washing machine WG44B2040 | Home Connect (remote power-on works; starting needs Remote Start pressed on the machine) |
| Kitchen | Echo Dot | Alexa Devices |
| Living room / Kitchen / Studio | Echo Dot ×3 + Alexa group "Everywhere" | Alexa Devices (now playing and controls); playback started via `send_text_command`; YouTube Music library (Music Assistant) played on Spotify |
| Hallway | Hallway light | IKEA → Matter (`light.hallway_light`, motion-controlled) |
| Hallway | Hallway motion sensor | IKEA → Matter |
| Hallway | Main Door Sensor | IKEA → Matter |
| Hallway | TIMMERFLOTTE temperature and humidity sensor, paired 2026-12-12 | IKEA → Matter (`sensor.hallway_temperature`, `sensor.hallway_humidity`) |
| Bathroom | MYGGBETT door/window sensor on the bathroom window, paired 2026-12-12 | IKEA → Matter (`binary_sensor.bathroom_window`, device class window); drives the bathroom window heating automation |
| Hallway | Radiator (manual valve head, 0–5, not smart) | Modelled via `input_number.hallway_radiator_setting` (`ha/packages/heating_cost.yaml`) |
| Kitchen | Radiator (manual valve head, 0–5, not smart) | Modelled via `input_number.kitchen_radiator_setting` (set by hand in the dashboard, Climate tab) |
| Hallway | ~~IKEA DIRIGERA hub~~ | Removed 2026-11-24 (returned); replaced by the SONOFF Dongle Max as Thread border router |
| Studio | Studio Lamp — one lamp, 3 IKEA bulbs (Alexa "Studio Lamp 1–3") | IKEA → Matter (HA light group) |
| Studio | Studio Light (ceiling) | IKEA → Matter |
| Studio | BILRESA scroll wheel | IKEA → Matter |
| Studio | BILRESA dual button on the desk, paired 2026-12-12 | IKEA → Matter (`event.studio_bilresa_dual_button_studio_desk_button_1` / `_2`) |
| Studio | Meross presence sensor, Matter-over-Thread, 3 zones | Matter over Thread |
| Studio | Roborock Q5 Pro (dock) | Roborock |
| Studio | Echo Dot | Alexa Devices |
| Balcony | Balcony lights (LEDVANCE SMART+ Wi-Fi plug, Tuya-based) | LocalTuya (Marketplace, `xZetsubou/hass-localtuya`), fully local, no cloud account. Key from the LEDVANCE app (device → Home Assistant). `light.balcony_lights` (DP 1) + `sensor.balcony_lights_power` (DP 19, polled every 30 s) + `sensor.balcony_lights_energy` (kWh, Integral helper) |
| Living, Studio, Bedroom, Bathroom | tado° X radiator thermostats (temp + humidity) | tado X (community) + Matter |

## Pairing status (2026-11-25)
**In Home Assistant:** all IKEA lights (including Living Room Light 2 and Studio Light), the remotes, door and motion sensors, the ALPSTUGA, the Meross presence sensor, tado X, the Roborock, the Siemens washer, the 3 Echo Dots, the Kasa lamp, the rice cooker plug and the LEDVANCE balcony plug (paired 2026-12-12), and five new IKEA Matter devices paired 2026-12-12: TIMMERFLOTTE (hallway), MYGGBETT (bathroom window) and three BILRESA dual buttons (bedroom right side, studio desk, living room sofa).

**Still missing:** the Philips HTL3320 soundbar, and the Hisense TV as a media player (on/off already works through Alexa).

## Open items
- Heating comparison: `ista_compare` custom component adds `sensor.ista_heating_vs_average` (vs ista's average comparable user, from the core ista EcoTrend data).
- Electricity: Rabot Energy account via the unofficial `rabot_account` integration (cost and billing only; no live meter data yet, see `gaps.md`).
- Govee fan offline and H5075 thermometers need Bluetooth (adapter or Govee gateway).
- Philips HTL3320 soundbar: no HA route chosen yet.
- Hisense TV as a real media player (today: on/off via Alexa only).
