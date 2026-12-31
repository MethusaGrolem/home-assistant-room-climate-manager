# Room Climate Manager

Home Assistant custom integration for managing existing room thermostats from
window contacts, per-room target temperatures, a day/night schedule, and an
optional presence entity.

## Features

- Add one integration entry per room and select its climate entity and window
  or door contact sensors.
- Set apartment-wide day/night defaults, then optionally override either
  temperature for a room (for example, bathroom 22 °C and bedroom 18 °C).
- Apartment defaults, schedule, away temperature, window temperature, and
  presence selection are shared across all room entries. Editing them in any
  room entry updates the other entries as well.
- Configure the day and night start times and a target for away mode.
- Select a `person`, `device_tracker`, or `binary_sensor` for presence. A
  `person`/`device_tracker` is considered home when its state is `home`; a
  binary sensor is considered home when its state is `on`.
- On an open window, lower the thermostat setpoint to the configured open-window
  temperature. When it closes, the current schedule/presence target is applied.
- Adds status and managed-target sensors for each room.

The integration only changes the thermostat's target temperature; it does not
change its HVAC mode. It polls every 30 seconds and avoids redundant service
calls. Sensor `on` means an open contact.

## Install with HACS

1. Add this repository as a custom repository in HACS, category **Integration**.
2. Install **Room Climate Manager** and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and search for
   **Room Climate Manager**.
4. Create one entry per room. The first entry sets apartment-wide defaults;
   later entries inherit them. Editing global settings in any room updates the
   other entries. Room overrides remain independent.

The thermostat entity can only be assigned to one Room Climate Manager entry.
After setup, edit an entry from **Settings → Devices & services** to change its
configuration.

## Development

The integration lives in `custom_components/room_climate_manager`. Copy that
directory into the Home Assistant configuration's `custom_components` folder
for local testing. The minimum declared Home Assistant version is 2024.6.
