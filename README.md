# RAM temperature reader

[![Version](https://img.shields.io/github/v/release/mg-omarchy-plugins/ram-temp-reader?label=version)](https://github.com/mg-omarchy-plugins/ram-temp-reader/releases)

An [Omarchy](https://omarchy.org) shell plugin that reads the temperature of DDR5 memory in the background, on laptops where Linux does not. It has no window or icon of its own: [System gauges](https://github.com/mg-omarchy-plugins/system-gauges) shows the numbers.

## Do you need it?

Only if the RAM dials in System gauges show a dash and your computer has DDR5 memory.

Every DDR5 module has a temperature sensor, on the chip that also describes the module to the computer. Some firmware write-protects that chip. Linux then leaves the sensor alone, because its driver has to write to it around sleep, and failing to do so caused trouble on waking. Reading the temperature needs no writing, so that is all this does.

## Install

```bash
omarchy plugin add https://github.com/mg-omarchy-plugins/ram-temp-reader
omarchy plugin enable mg.ram-temp-reader
~/.config/omarchy/plugins/mg.ram-temp-reader/setup install
```

The last step asks for your password. It prints the temperatures it finds, or says why there are none and installs nothing. Run it again after updating the plugin.

To remove it, run `setup remove` first and then `omarchy plugin remove mg.ram-temp-reader`.

## What it installs

Shell plugins have no administrator rights, and the memory bus needs them. So there are two parts:

- **A system service**, `mg-ram-temp-reader`, reads the sensors every 2 seconds. Its program is copied to `/usr/local/lib/mg-ram-temp-reader/`, where only an administrator can change it.
- **The plugin** checks once a minute that the service is there, and notifies you if it is missing or has failed. Clicking the notification runs `setup install` in a terminal.

The service saves to `/run/mg-ram-temp-reader/temperatures.json`, which any program can read:

```json
{ "celsius": [46.5, 40.5] }
```

There is one number per module in slot order, or `null` for one that did not answer.

## Is it safe?

- It never writes to a memory module. The program has no code for it.
- It only looks at the mainboard's own bus, not at those of screens and graphics cards, and only at the addresses memory modules have.
- It runs as root, but systemd takes away nearly everything root can do: no network, no home folders, no other devices, and a read-only system.
- It steps aside when Linux reports the temperatures itself.

So far it is tested on one laptop, with an Intel processor and two DDR5 modules. It looks for the bus of AMD boards by name as well, but that is untested.

## Develop

```bash
node --test tests/
python3 tests/test_reader.py
sudo python3 -I reader.py --once
omarchy plugin validate .
```

## Versions

The [releases page](https://github.com/mg-omarchy-plugins/ram-temp-reader/releases) says what changed in each version. The middle number goes up for new features, the last one for fixes. `omarchy plugin update mg.ram-temp-reader` brings the newest.

## License

[MIT](LICENSE)
