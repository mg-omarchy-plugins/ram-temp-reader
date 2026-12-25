#!/usr/bin/env python3
"""Saves the temperature of DDR5 memory modules to a small file, over and over.

Linux leaves these sensors alone when the firmware write-protects the chip they
sit on. Reading them still works, and reading is all this does: read() below is
the only way it talks to a chip, and it has no counterpart for writing.

  reader.py          save to $RUNTIME_DIRECTORY/temperatures.json every 2 seconds
  reader.py --once   print the temperatures and stop

The file is {"celsius": [46.5, 40.5]}, one number per module in slot order, or
null for a module that did not answer.
"""
import array
import fcntl
import glob
import json
import os
import struct
import sys
import time

INTERVAL = 2
PATIENCE = 15  # rounds in a row without any answer before giving up

# From linux/i2c-dev.h and linux/i2c.h
I2C_SLAVE, I2C_SMBUS = 0x0703, 0x0720
SMBUS_READ, BYTE_DATA, WORD_DATA = 1, 2, 3

# From the SPD5118 standard, JESD300-5
ADDRESSES = range(0x50, 0x58)
TYPE, CAPABILITY, SENSOR_CONFIG, TEMPERATURE = 0x00, 0x05, 0x1A, 0x31
IS_SPD5118 = 0x1851  # 0x51 0x18, low byte first
HAS_SENSOR, SENSOR_OFF = 0x02, 0x01


def read(bus, address, register, size):
    """One register of one chip, or None when it does not answer."""
    data = array.array("B", bytes(34))
    try:
        # Refused while a kernel driver has the chip, which is then not ours to read.
        fcntl.ioctl(bus, I2C_SLAVE, address)
        fcntl.ioctl(bus, I2C_SMBUS, struct.pack("BBIP", SMBUS_READ, register, size, data.buffer_info()[0]))
    except OSError:
        return None
    return data[0] | data[1] << 8 if size == WORD_DATA else data[0]


def celsius(word):
    """Bits 2 to 12 hold quarter degrees, the highest of them the sign."""
    if word is None:
        return None
    quarters = word >> 2 & 0x7FF
    return (quarters - 0x800 if quarters & 0x400 else quarters) / 4


def buses(root="/sys/bus/i2c/devices"):
    """The mainboard's own buses. Those of screens and graphics cards are not touched."""
    for path in sorted(glob.glob(root + "/i2c-*/name")):
        with open(path) as handle:
            if handle.read().startswith("SMBus"):
                yield "/dev/" + os.path.basename(os.path.dirname(path))


def has_sensor(bus, address, read=read):
    if read(bus, address, TYPE, WORD_DATA) != IS_SPD5118:
        return False
    capability = read(bus, address, CAPABILITY, BYTE_DATA)
    config = read(bus, address, SENSOR_CONFIG, BYTE_DATA)
    return bool(capability is not None and capability & HAS_SENSOR and config is not None and not config & SENSOR_OFF)


def find():
    modules = []
    for path in buses():
        try:
            bus = os.open(path, os.O_RDWR)  # what the kernel asks for, also to read
        except OSError as error:
            print("Cannot open %s: %s" % (path, error.strerror), file=sys.stderr)
            continue
        found = [(bus, address) for address in ADDRESSES if has_sensor(bus, address)]
        if not found:
            os.close(bus)
        modules += found
    return modules


def kernel_reports(root="/sys/class/hwmon"):
    for path in glob.glob(root + "/hwmon*/name"):
        with open(path) as handle:
            if handle.read().strip() == "spd5118":
                return True
    return False


def temperatures(modules):
    return [celsius(read(bus, address, TEMPERATURE, WORD_DATA)) for bus, address in modules]


def save(path, values):
    with open(path + ".new", "w") as handle:
        json.dump({"celsius": values}, handle)
    os.replace(path + ".new", path)


def main():
    if kernel_reports():
        print("Linux reports the memory temperature on this computer itself, so there is nothing to do.")
        return 3 if "--once" in sys.argv else 0
    modules = find()
    if not modules:
        print("Found no memory module with a temperature sensor. DDR5 modules have one.", file=sys.stderr)
        return 1
    if "--once" in sys.argv:
        print("  ".join("-" if value is None else "%.1f °C" % value for value in temperatures(modules)))
        return 0

    path = os.path.join(os.environ["RUNTIME_DIRECTORY"], "temperatures.json")
    silent = 0
    while silent < PATIENCE:
        values = temperatures(modules)
        silent = 0 if any(value is not None for value in values) else silent + 1
        save(path, values)
        time.sleep(INTERVAL)
    print("The memory modules stopped answering.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
