# nice!view eldritch

A ZMK custom status screen for the nice!view. It is based on
[nice-view-gem](https://github.com/M165437/nice-view-gem) by Michael
Schmidt-Voigt.

| Central | Peripheral |
| --- | --- |
| ![Central display](docs/central.png) | ![Peripheral display](docs/peripheral.gif) |

## Displays

The central half (usually the left) shows:

- Signal (USB or Bluetooth) and battery level.
- The name of the last key that you pressed, in a frame at the top of the WPM
  area. Examples: `a`, `A`, `!`, `ENTER`, `VOL+`, `G+C` (GUI and C).
- The WPM chart and the WPM value.
- The Bluetooth profiles as eyes. The active profile has an open eye.
- The name of the highest active layer.

The peripheral half shows signal, battery level and an eye with tentacles. The
slit pupil narrows and widens slowly.

### Key name prefixes

| Prefix | Modifier |
| --- | --- |
| `C` | Control |
| `A` | Alt or Option |
| `S` | Shift, only when the shifted character is not shown |
| `G` | GUI (Command, Windows or Super) |

Letters show in lowercase when you press them alone. Shift shows the uppercase
letter or the shifted symbol, for example `!` for Shift+1.

## Usage

Add the module to your `config/west.yml`:

```yaml
manifest:
  remotes:
    - name: zmkfirmware
      url-base: https://github.com/zmkfirmware
    - name: matthewwalk
      url-base: https://github.com/matthewwalk
  projects:
    - name: zmk
      remote: zmkfirmware
      revision: main
      import: app/west.yml
    - name: nice-view-eldritch
      remote: matthewwalk
      revision: main
  self:
    path: config
```

Use the `nice_view_eldritch` shield in place of `nice_view` in your
`build.yaml`:

```yaml
include:
  - board: nice_nano//zmk
    shield: sofle_left nice_view_adapter nice_view_eldritch
  - board: nice_nano//zmk
    shield: sofle_right nice_view_adapter nice_view_eldritch
```

Turn on the custom status screen in your `.conf` file:

```conf
CONFIG_ZMK_DISPLAY=y
CONFIG_ZMK_DISPLAY_STATUS_SCREEN_CUSTOM=y
```

## Configuration

| Option | Type | Description | Default |
| --- | --- | --- | --- |
| `CONFIG_NICE_VIEW_ELDRITCH_ANIMATION` | bool | Animate the pupil. Set to `n` to show a still image and save battery. | y |
| `CONFIG_NICE_VIEW_ELDRITCH_ANIMATION_MS` | int | The length of one animation loop, in milliseconds. | 4000 |
| `CONFIG_NICE_VIEW_ELDRITCH_WPM_FIXED_RANGE` | bool | Use a fixed range for the WPM chart. Set to `n` for a range that follows the last 10 values. | y |
| `CONFIG_NICE_VIEW_ELDRITCH_WPM_FIXED_RANGE_MAX` | int | The maximum of the fixed WPM range. | 100 |
| `CONFIG_NICE_VIEW_WIDGET_INVERTED` | bool | Invert the display colors. | n |

## Change the art

The art is `art/eye.png`. It is a 1-bit image, 68 px wide and at most 126 px
tall, drawn as it looks on the display: white is a lit pixel and black is the
background.

`tools/gen_art.py` reads the art and removes isolated specks of 5 pixels or
fewer. It then makes the pupil frames and writes the LVGL images to
`boards/shields/nice_view_eldritch/assets/`. It also writes previews of both
displays to `docs/`, drawn with the module's own font and icons. If you change
the art, set the pupil position (`PUPIL_COLUMN` and `PUPIL_ROWS`) in the script
to match. Then run it:

```sh
uv run --with pillow tools/gen_art.py
```

## Credits

- [nice-view-gem](https://github.com/M165437/nice-view-gem) by Michael
  Schmidt-Voigt, MIT license. This module keeps its layout and most of its
  widgets.
- [Pixel Operator](https://www.dafont.com/pixel-operator.font) font by Jayvee
  Enaguas, CC0.
