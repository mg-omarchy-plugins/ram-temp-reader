import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import reader


def chip(**changes):
    registers = {reader.TYPE: 0x1851, reader.CAPABILITY: 0x03, reader.SENSOR_CONFIG: 0x00}
    registers.update({getattr(reader, name): value for name, value in changes.items()})
    return lambda bus, address, register, size: registers[register]


class Reader(unittest.TestCase):
    def test_celsius(self):
        self.assertEqual(reader.celsius(0x02E8), 46.5)
        self.assertEqual(reader.celsius(0x0288), 40.5)
        self.assertEqual(reader.celsius(0x0000), 0)
        self.assertEqual(reader.celsius(0x1FFC), -0.25)
        self.assertEqual(reader.celsius(0xE2E8), 46.5)  # the bits above are not part of it
        self.assertIsNone(reader.celsius(None))

    def test_only_a_module_with_a_running_sensor_counts(self):
        self.assertTrue(reader.has_sensor(0, 0x51, chip()))
        self.assertFalse(reader.has_sensor(0, 0x51, chip(TYPE=0x0C23)))
        self.assertFalse(reader.has_sensor(0, 0x51, chip(TYPE=None)))
        self.assertFalse(reader.has_sensor(0, 0x51, chip(CAPABILITY=0x01)))
        self.assertFalse(reader.has_sensor(0, 0x51, chip(SENSOR_CONFIG=0x01)))
        self.assertFalse(reader.has_sensor(0, 0x51, chip(SENSOR_CONFIG=None)))

    def test_only_the_mainboard_buses_are_looked_at(self):
        with tempfile.TemporaryDirectory() as root:
            for number, name in enumerate(("NVIDIA i2c adapter 1 at 2:00.0", "SMBus I801 adapter at 0000:80:1f.4", "Synopsys DesignWare I2C adapter")):
                os.mkdir("%s/i2c-%d" % (root, number))
                with open("%s/i2c-%d/name" % (root, number), "w") as handle:
                    handle.write(name + "\n")
            self.assertEqual(list(reader.buses(root)), ["/dev/i2c-1"])

    def test_saved_file(self):
        with tempfile.TemporaryDirectory() as root:
            path = root + "/temperatures.json"
            reader.save(path, [46.5, None])
            with open(path) as handle:
                self.assertEqual(json.load(handle), {"celsius": [46.5, None]})
            self.assertEqual(os.listdir(root), ["temperatures.json"])


if __name__ == "__main__":
    unittest.main()
