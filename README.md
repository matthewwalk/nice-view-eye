# nice!view eldritch

A ZMK custom status screen for the nice!view. It is based on
[nice-view-gem](https://github.com/M165437/nice-view-gem) by Michael
Schmidt-Voigt.

| Central | Peripheral |
| --- | --- |
| ![Central display](docs/central.png) | ![Peripheral display](docs/peripheral.png) |

## Displays

The central half (usually the left) shows:

- Signal (USB or Bluetooth) and battery level.
- The name of the last key that you pressed, at the top of the WPM area. Examples: `a`, `A`, `!`, `enter`, `vol+`, `g+c` (GUI and C).
- The WPM chart and the WPM value.
- The Bluetooth profiles as eyes. The active profile has an open eye.
- The name of the highest active layer.

The peripheral half shows signal, battery level and an eye with tentacles.

### Key name prefixes

| Prefix | Modifier |
| --- | --- |
| `c` | Control |
| `a` | Alt or Option |
| `s` | Shift, only when the shifted character is not shown |
| `g` | GUI (Command, Windows or Super) |

Names show in lowercase, so they use the gothic font. Shift alone shows the
uppercase letter or the shifted symbol, for example `A` for Shift+A and `!`
for Shift+1.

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
| `CONFIG_NICE_VIEW_ELDRITCH_WPM_FIXED_RANGE` | bool | Use a fixed range for the WPM chart. Set to `n` for a range that follows the last 10 values. | y |
| `CONFIG_NICE_VIEW_ELDRITCH_WPM_FIXED_RANGE_MAX` | int | The maximum of the fixed WPM range. | 100 |
| `CONFIG_NICE_VIEW_WIDGET_INVERTED` | bool | Invert the display colors. | n |

## Change the art

The art is `art/eye.png`. It is a 1-bit image, 68 px wide and at most 126 px
tall, drawn as it looks on the display: white is a lit pixel and black is the
background.

The Bluetooth profile eyes are `art/bt_indicator_eye_open.png` (the active
profile) and `art/bt_indicator_eye_closed.png` (the other profiles). They are
1-bit and must be the same size. Five eyes with 3 px between them must fit in
68 px, so an eye is at most 11 px wide. The row of eyes stays centered when
you change the size.

To draw them, open `tools/pixel_editor.html` in a browser. The editor has a
pen and an eraser, a selection that you can move (to center the art, select
all and nudge it with the arrow keys), zoom, frames with onion skin, and a 1x
preview that plays the frames. Set the width and height in the toolbar and
click New for a blank canvas. Open takes the size of the image that you open.
The editor saves all frames side by side in one PNG strip. In Chrome and
Edge, Save writes back to the file that you opened. Other browsers download
the PNG.

`tools/gen_art.py` converts the art and the eyes to LVGL images in
`boards/shields/nice_view_eldritch/assets/`. It also writes previews of both
displays to `docs/`, drawn with the module's own font and icons. Run it after
you change the art:

```sh
make art   # the same as: uv run --with pillow tools/gen_art.py
```

## Change the font

The labels use a gothic font for a to z, 0 to 9 and `%`. Uppercase letters
and other symbols come from Pixel Operator. The glyphs are in `art/font.png`,
a 1-bit sheet of 68 x 128 px that you can edit in `tools/pixel_editor.html`.
Each character has a cell of 13 x 16 px, 5 cells for each row, in the order
a to z, 0 to 9, `%`. Draw each character from the left edge of its cell.
Rows 0 to 10 of a cell are above the baseline, and rows 11 to 14 are for
descenders. If a cell is empty, its character comes from Pixel Operator.

After you change the sheet, generate the font and the previews:

```sh
make font  # runs tools/gen_font.py, then tools/gen_art.py
```

## Credits

- [nice-view-gem](https://github.com/M165437/nice-view-gem) by Michael
  Schmidt-Voigt, MIT license. This module keeps its layout and most of its
  widgets.
- [Pixel Operator](https://www.dafont.com/pixel-operator.font) font by Jayvee
  Enaguas, CC0.
- [Pixel Gothic](https://www.fontriver.com/font/pixel_gothic/) font by Kajetan
  Andrzejak, listed as free. The lowercase letters in `art/font.png` come from
  it.
