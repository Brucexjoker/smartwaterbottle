# Smart Water Bottle: app developer guide

This guide is for whoever builds the phone app. It tells you how the bottle talks to a phone, what the data means, and how to work out hydration numbers from it. Everything here matches the firmware in `firmware/src/main.cpp`. If the two ever disagree, the firmware is right, so tell the owner.

For the hardware and the rest of the project, see the [main README](../README.md).

## 1. What the app does

The bottle measures the water level, logs each drink, and shows the temperature. It sleeps most of the time and talks to a phone over Bluetooth Low Energy (BLE). It keeps no history for long, so **the app is where history lives**.

The app should:

1. Find the bottle and connect over BLE.
2. Set the bottle's clock (it has no battery-backed clock).
3. Download the drink and refill events it has logged, and tell the bottle they were received.
4. Store the events and work out daily intake, goals, charts and reminders.
5. Optionally show live level and temperature, and change the daily goal.

## 2. Quick start without writing code

You can see real data in a few minutes using the tools in `tools/`.

1. **Start Bluetooth on the bottle.** Hold the **DOWN** button until the screen shows "BLE advertising", or use Menu > Bluetooth > OK. If the screen is dark, the keys are locked: hold **OK for 2.5 s** first. The bottle advertises for **60 seconds**, then stops.
2. **Chrome page:** open `tools/ble-test.html` in Chrome or Edge (Firefox has no Web Bluetooth). Press Connect and pick `SmartBottle-XXXX`. You get live cards, charts, and buttons for every command below.
3. **Python:** `python3 -m venv venv && venv/bin/pip install bleak && venv/bin/python tools/ble_monitor.py` connects, sets the clock, downloads and acknowledges events, and prints live status.
4. **nRF Connect** (phone app) also works with the UUIDs below.

The bottle accepts **one connection at a time**. Close the Chrome page or the Python monitor before connecting from another client.

## 3. Connection behaviour

| Fact | Detail |
|---|---|
| Name | `SmartBottle-XXXX`, where XXXX is the last two bytes of the board's MAC address (for example `SmartBottle-BF30`) |
| Advertising | Starts only when the user asks (hold DOWN, or the Bluetooth menu). Lasts **60 s**, or until a phone connects |
| Filter | The advertisement carries the service UUID, so scan with a service filter |
| After disconnect | The bottle does **not** advertise again by itself. The user must start it again |
| Connections | One at a time |
| Security | **None yet.** No pairing, no bonding, no encryption. Anyone nearby can connect while it advertises |
| Phone permissions | Android 12 and later: `BLUETOOTH_SCAN` and `BLUETOOTH_CONNECT`. Older Android: location permission for scanning. iOS: Bluetooth usage description |

**Design consequence:** today a human has to start advertising on the bottle before the app can connect, so the app needs a clear "connect" screen, and background auto-connect will not work yet. Later firmware will advertise by itself for a few seconds after each lid close, which will make background sync possible. Design the connection code so that it works for both.

## 4. The BLE service

All UUIDs share the base `b07e1000-5a1c-4d6e-9a53-0b0771e0000N`.

| Item | UUID | Properties |
|---|---|---|
| Service | `b07e1000-5a1c-4d6e-9a53-0b0771e00001` | |
| **Status** | `b07e1000-5a1c-4d6e-9a53-0b0771e00002` | Read, Notify |
| **Events** | `b07e1000-5a1c-4d6e-9a53-0b0771e00003` | Notify |
| **Control** | `b07e1000-5a1c-4d6e-9a53-0b0771e00004` | Write, Write without response |

**All numbers are little-endian.** The default MTU (23) is enough: every packet is 12 bytes or less.

### 4.1 Status (10 bytes)

Read it once after connecting, and subscribe to notifications: the bottle pushes a new status **once a second** while connected.

| Offset | Type | Field | Meaning |
|---|---|---|---|
| 0 | u16 | `level_ml` | Water in the bottle now, in ml |
| 2 | i16 | `temp_x100` | Temperature in hundredths of a degree C (2285 = 22.85 C). **-32768 means "no reading"** (probe missing): show "--" |
| 4 | u8 | `battery_pct` | Battery percentage. **A placeholder for now** (always 87) |
| 5 | u16 | `today_ml` | Intake today according to the bottle |
| 7 | u16 | `goal_ml` | Daily goal in ml |
| 9 | u8 | `flags` | See below |

**Status flags**

| Bit | Mask | Meaning |
|---|---|---|
| 0 | 0x01 | The clock has been set since the bottle started |
| 1 | 0x02 | A clock resync is due (never synced, or more than 24 hours ago) |
| 2 | 0x04 | Logging is **locked**: the bottle shows the level but records no drinks |

### 4.2 Events (12 bytes each)

One notification per drink, refill or correction. They arrive only after you send the sync command (section 5).

| Offset | Type | Field | Meaning |
|---|---|---|---|
| 0 | u32 | `ts` | Unix time in seconds, **UTC**. If flag bit 7 is set, it is seconds since the bottle started instead |
| 4 | u16 | `level_ml` | Level after the event, in ml |
| 6 | i16 | `delta_ml` | Change in ml. **Negative = drink**, positive = refill or correction |
| 8 | i16 | `temp_x100` | Temperature at the time (-32768 = no reading) |
| 10 | u8 | `flags` | See below |
| 11 | u8 | `seq` | Sequence number, wraps from 255 to 0 |

**Event flags**

| Bit | Mask | Meaning |
|---|---|---|
| 0 | 0x01 | **Refill**: the user added water. Not a drink |
| 2 | 0x04 | **Correction**: the user used "Undo last drink". `delta_ml` is positive and **cancels an earlier drink** |
| 6 | 0x40 | The time is **approximate** (restored from memory after a reset) |
| 7 | 0x80 | The clock was **not set**: `ts` is seconds since boot, not a real time |

A **drink** has no flags 0 or 2 set and a negative `delta_ml`.

A **1-byte notification with value `0x00`** marks the end of a sync. It is not an event.

### 4.3 Control commands (write)

The first byte is the command.

| Byte 0 | Payload | Action |
|---|---|---|
| `0x01` | `u32` unix time (UTC), then optionally `i16` timezone in **minutes east of UTC** | Set the clock and timezone. Example for India: `330` |
| `0x02` | `u8` sequence number | Acknowledge all events up to and including this one, so the bottle frees them |
| `0x03` | none | Send all unacknowledged events, then the end marker |
| `0x04` | `u16` goal in ml | Set the daily goal. The bottle clamps it to 500-5000 |
| `0x05` | `u8`: 1 = lock, 0 = unlock | Lock or unlock drink logging |
| `0x06` | none (write the single byte `0x06`) | **Find my bottle**: the buzzer plays alternating high and low beeps for about 3 seconds. If the user turned Sound off on the bottle, it stays silent, so show a hint such as "Sound is off on the bottle" if nothing seems to happen |

The timezone is used only by the bottle to show local time and to roll "today" over at local midnight. Event timestamps are always UTC.

## 5. Sync procedure

Do this on every connection:

1. Connect, discover the service, and find the three characteristics.
2. Subscribe to **Status** and **Events** notifications.
3. Read Status once.
4. Write `0x01` with the current time and timezone. (The bottle has no battery-backed clock, so it needs this every time.)
5. Write `0x03` to ask for the events.
6. Collect event notifications (12 bytes) until the **1-byte `0x00`** arrives. They come paced about 30 ms apart.
7. Store the events.
8. Write `0x02` with the **`seq` of the last event received**. If you received none, skip this.

```
pending = []
on Events notification:
    if length == 1:                    # end marker
        save(pending)
        if pending: write Control [0x02, pending.last.seq]
        pending = []
    else:
        pending.append(parse12(bytes))
```

**Rules that keep the data correct**

- **Always acknowledge after the events are safely saved**, never before. Unacknowledged events are sent again on the next sync.
- **De-duplicate.** If a sync is interrupted, the same events can arrive twice. Use `(device id, ts, seq)` as the key.
- **`seq` wraps at 256.** Don't use it as a global unique number. The bottle holds at most 64 unacknowledged events (the oldest are dropped beyond that).
- **Events are lost if the bottle restarts** before you sync them: the log is in memory only. Sync often.
- **Send the time before syncing.** Events logged before the clock was set carry flag 0x80 (seconds since boot) or 0x40 (approximate). Store them, but mark the time as uncertain.

## 6. Turning events into hydration numbers

For each event:

| Event | Effect on the day's intake |
|---|---|
| Drink (negative `delta_ml`, no flags 0 or 2) | adds `-delta_ml` |
| Correction (flag 0x04, positive `delta_ml`) | subtracts `delta_ml` |
| Refill (flag 0x01) | none. It records that the bottle was refilled |

```
intake(day) = sum of (-delta_ml) over drinks on that day
              - sum of delta_ml  over corrections on that day
```

- **A day** runs from **local midnight** to local midnight in the user's timezone. Convert the UTC `ts` using the phone's timezone.
- `today_ml` in the Status packet is the bottle's own running total. It is handy for a live display, but the app's own sum over the stored events is the source of truth.
- **Daily goal:** about 30 to 35 ml per kg of body weight, plus about 350 to 500 ml per 30 minutes of exercise, and a little more in hot weather. Let the user override it, and send it to the bottle with `0x04`. Show a disclaimer: this is guidance, not medical advice.
- **Other useful numbers:** progress to goal, time since the last drink, a 7-day average, streaks, intake by hour, and the average drink size.
- **Timing:** the bottle measures the level every 2 minutes by default, so a drink is logged up to about 2 minutes after it happens, and several sips within one interval arrive as a single event. The timestamp is the time of the measurement, not of the sip.
- **Odd events:** a single drink above about 1000 ml is probably a spill or a pour-out. Flag it for the user instead of counting it silently.

## 7. Suggested storage

A local SQLite database is enough to start (Drift for Flutter, Room for Android).

```sql
CREATE TABLE device (
  id TEXT PRIMARY KEY,            -- BLE address or id
  name TEXT,
  last_sync_utc INTEGER
);

CREATE TABLE event (
  device_id TEXT NOT NULL,
  ts INTEGER NOT NULL,            -- unix seconds, UTC
  seq INTEGER NOT NULL,           -- 0-255
  delta_ml INTEGER NOT NULL,
  level_ml INTEGER NOT NULL,
  temp_c REAL,                    -- null when there was no reading
  kind TEXT NOT NULL,             -- 'drink' | 'refill' | 'correction'
  time_quality TEXT NOT NULL,     -- 'ok' | 'approximate' | 'unknown'
  PRIMARY KEY (device_id, ts, seq)
);

CREATE TABLE profile (
  weight_kg REAL, daily_goal_ml INTEGER, timezone_min INTEGER
);
```

## 8. Reference code

These are the smallest working examples. The complete working clients are `tools/ble-test.html` (JavaScript, Web Bluetooth) and `tools/ble_monitor.py` (Python, bleak). Read them first: they were tested against a real bottle.

**Parsing (JavaScript)**

```js
function parseStatus(dv) {            // dv: DataView of the 10 bytes
  const t = dv.getInt16(2, true);
  return {
    levelMl: dv.getUint16(0, true),
    tempC: t === -32768 ? null : t / 100,
    batteryPct: dv.getUint8(4),
    todayMl: dv.getUint16(5, true),
    goalMl: dv.getUint16(7, true),
    clockSet: !!(dv.getUint8(9) & 1),
    resyncDue: !!(dv.getUint8(9) & 2),
    locked: !!(dv.getUint8(9) & 4),
  };
}

function parseEvent(dv) {             // dv: DataView of the 12 bytes
  const flags = dv.getUint8(10), t = dv.getInt16(8, true);
  return {
    ts: dv.getUint32(0, true),
    levelMl: dv.getUint16(4, true),
    deltaMl: dv.getInt16(6, true),
    tempC: t === -32768 ? null : t / 100,
    kind: (flags & 4) ? 'correction' : (flags & 1) ? 'refill' : 'drink',
    timeQuality: (flags & 0x80) ? 'unknown' : (flags & 0x40) ? 'approximate' : 'ok',
    seq: dv.getUint8(11),
  };
}

// set the clock (time in seconds, timezone in minutes east of UTC)
const b = new Uint8Array(7), v = new DataView(b.buffer);
b[0] = 0x01; v.setUint32(1, Math.floor(Date.now() / 1000), true);
v.setInt16(5, -new Date().getTimezoneOffset(), true);
```

**Flutter outline** (a sketch with the `flutter_blue_plus` package, not tested):

```dart
const svc = 'b07e1000-5a1c-4d6e-9a53-0b0771e00001';
await FlutterBluePlus.startScan(withServices: [Guid(svc)], timeout: const Duration(seconds: 15));
// pick the SmartBottle-XXXX result, then:
await device.connect();
final services = await device.discoverServices();
// find characteristics ending in ...0002 (status), ...0003 (events), ...0004 (control)
await events.setNotifyValue(true);
events.onValueReceived.listen((bytes) { /* 1 byte = end marker, 12 bytes = event */ });
await control.write([0x01, ...timeBytes]);   // set clock
await control.write([0x03]);                  // sync
```

## 9. Screens the app should have

1. **Connect:** scan, list `SmartBottle-XXXX`, a hint "Hold DOWN on the bottle to start Bluetooth".
2. **Home:** today's intake against the goal, the live level and temperature, the last sync time.
3. **History:** a 7-day chart, the daily totals, and a list of events.
4. **Goal and profile:** weight, activity, the goal (sent to the bottle with `0x04`).
5. **Reminders:** the app can raise phone notifications from the intake and the time since the last drink. The bottle also buzzes and vibrates by itself every N minutes (set on the bottle).
6. **Bottle:** battery, lock state (with a lock or unlock button, using `0x05`), time-sync status.

## 10. Known limits and planned changes

| Item | State |
|---|---|
| Pairing and encryption | Not implemented. Plan for bonding later |
| Event log | In memory only (64 events). A flash log of about 4000 events is planned |
| Battery percentage | Placeholder |
| Raw distance from the level sensor | Not in the Bluetooth data (visible on the bottle in Menu > Settings > Sensor test) |
| Background auto-connect | Not possible until the bottle advertises after each lid close (needs the lid sensor, not built yet) |
| Protocol version field | None yet. Any breaking change will be announced in this file |

**If you need a change to the protocol** (an extra field, a new command), open an issue or message the owner, and describe what the app needs. The packet sizes are fixed in the firmware, so changes must be agreed first.

## 11. Testing without a bottle

- Feed the parsers with fixed byte arrays (see the examples above) and check the numbers. For instance, status bytes `8A 02 ED 08 57 E2 04 60 09 04` mean 650 ml, 22.85 C, 87 %, 1250 ml today, a 2400 ml goal, and logging locked.
- An event `01 00 00 00 90 01 06 00 00 80 04 03` (flags `0x04`) is a correction of +6 ml at seq 3, with no temperature reading.
- With a real bottle, a drink is real: pour or drink about 20 ml or more, and wait about 2 seconds for the level to settle. Pouring water out while the lock is **off** also counts as a drink, so use the lock when testing.
