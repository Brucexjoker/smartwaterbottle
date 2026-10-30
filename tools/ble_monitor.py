#!/usr/bin/env python3
"""Command-line monitor for the smart bottle (works without a browser).

Setup (once):
    python3 -m venv venv
    venv/bin/pip install bleak        # on Windows: venv\\Scripts\\pip install bleak

Run (first hold DOWN on the bottle so it advertises):
    venv/bin/python ble_monitor.py

It connects, sets the bottle's clock, downloads and acknowledges any logged events,
then prints live status until you press Ctrl+C.
Add --find to make the bottle beep (find my bottle) right after connecting.
"""
import argparse
import asyncio
import struct
import time

from bleak import BleakClient, BleakScanner

BASE = "b07e1000-5a1c-4d6e-9a53-0b0771e0000"
STATUS, EVENTS, CONTROL = BASE + "2", BASE + "3", BASE + "4"


def on_status(_, data: bytearray):
    level, temp, batt, today, goal, flags = struct.unpack("<HhBHHB", data)
    print(f"status  level={level} ml  temp={temp / 100:.2f} C  battery={batt}%  "
          f"today={today} ml  goal={goal} ml  clock={'not set' if not flags & 1 else 'resync due' if flags & 2 else 'synced'}")


async def main():
    print("scanning for SmartBottle (hold DOWN on the bottle to start advertising)...")
    dev = None
    while dev is None:
        dev = await BleakScanner.find_device_by_filter(
            lambda d, a: (d.name or "").startswith("SmartBottle"), timeout=10)
    print("found", dev.name, dev.address)

    async with BleakClient(dev) as client:
        seqs, done = [], asyncio.Event()

        def on_event(_, data: bytearray):
            if len(data) == 1:                       # end-of-sync marker
                done.set()
                return
            ts, level, delta, temp, flags, seq = struct.unpack("<IHhhBB", data)
            when = f"{ts}s since boot" if flags & 0x80 else time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))
            kind = "refill" if flags & 1 else "drink"
            print(f"event   #{seq} {when}  {delta:+d} ml ({kind})  level={level} ml  temp={temp / 100:.1f} C")
            seqs.append(seq)

        await client.start_notify(STATUS, on_status)
        await client.start_notify(EVENTS, on_event)

        tz_min = (time.localtime().tm_gmtoff or 0) // 60          # minutes east of UTC
        await client.write_gatt_char(CONTROL, bytes([0x01]) + struct.pack("<Ih", int(time.time()), tz_min))
        print(f"clock set (UTC{tz_min / 60:+g})")
        if args.find:
            await client.write_gatt_char(CONTROL, bytes([0x06]))
            print('find my bottle sent (about 3 s of beeps, if Sound is on)')
        await client.write_gatt_char(CONTROL, bytes([0x03]))
        try:
            await asyncio.wait_for(done.wait(), 10)
        except asyncio.TimeoutError:
            print("sync timed out")
        if seqs:
            await client.write_gatt_char(CONTROL, bytes([0x02, seqs[-1]]))
            print(f"acknowledged {len(seqs)} event(s)")
        else:
            print("no new events")

        print("live status (Ctrl+C to stop):")
        while client.is_connected:
            await asyncio.sleep(1)
        print("bottle disconnected")


parser = argparse.ArgumentParser(description="Smart bottle BLE monitor")
parser.add_argument('--find', action='store_true', help='make the bottle beep (find my bottle) after connecting')
args = parser.parse_args()

try:
    asyncio.run(main())
except KeyboardInterrupt:
    pass
