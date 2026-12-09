[![Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/mattwalk)

# nice!view eye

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

The peripheral half shows signal, battery level and an eye.

### Key name prefixes

| Prefix | Modifier |
| --- | --- |
| `c` | Control |
| `a` | Alt or Option |
| `s` | Shift, only when the shifted character is not shown |
| `g` | GUI (Command, Windows or Super) |

Names show in lowercase. Shift alone shows the uppercase letter or the
shifted symbol, for example `A` for Shift+A and `!`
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
    - name: nice-view-eye
      remote: matthewwalk
      revision: main
  self:
    path: config
```

Use the `nice_view_eye` shield in place of `nice_view` in your
`build.yaml`:

```yaml
include:
  - board: nice_nano//zmk
    shield: sofle_left nice_view_adapter nice_view_eye
  - board: nice_nano//zmk
    shield: sofle_right nice_view_adapter nice_view_eye
```

Turn on the custom status screen in your `.conf` file:

```conf
CONFIG_ZMK_DISPLAY=y
CONFIG_ZMK_DISPLAY_STATUS_SCREEN_CUSTOM=y
```

## Configuration

| Option | Type | Description | Default |
| --- | --- | --- | --- |
| `CONFIG_NICE_VIEW_EYE_WPM_FIXED_RANGE` | bool | Use a fixed range for the WPM chart. Set to `n` for a range that follows the last 10 values. | y |
| `CONFIG_NICE_VIEW_EYE_WPM_FIXED_RANGE_MAX` | int | The maximum of the fixed WPM range. | 100 |
| `CONFIG_NICE_VIEW_EYE_ANIMATION` | bool | Play the peripheral art if it is an animated GIF. Set to `n` to show only its first frame. | y |
| `CONFIG_NICE_VIEW_WIDGET_INVERTED` | bool | Invert the display colors. | n |

The shield sets `CONFIG_ZMK_DISPLAY_BLANK_ON_IDLE=n`, so the screen stays on.
Set it to `y` in your `.conf` to turn the screen off when the keyboard is idle.

## Change the art, icons and font

All images and the font are in `assets/`. `assets/assets.toml` gives the
source of each role on the screen, for example:

```toml
[fonts]
screen_font = "fonts/alkhemikal"

[icons]
bt_indicator_icon_enabled = "icons/eye_open.png"   # the active profile
bt_indicator_icon_disabled = "icons/eye_closed.png" # the other profiles

[art]
peripheral_art = "art/eye.gif"
```

To use another image or font, change the path in the manifest and run
`make assets`. The C code uses only the role names, so it does not change.

- The art (`peripheral_art`) is a 1-bit image, 68 px wide and at most 126 px
  tall, drawn as it looks on the display: white is a lit pixel and black is
  the background. A PNG gives a still image. An animated GIF plays in a loop,
  and each frame stays for its duration in the GIF. The preview shows the
  first frame.
- The two Bluetooth profile icons are 1-bit and must be the same size. Five
  of them with 3 px between them must fit in 68 px, so an icon is at most
  11 px wide. The row stays centered when you change the size.
- The other icons (`assets/icons/`) are 1-bit PNGs of the same kind.

To draw them, use the [pixel editor](#pixel-editor).

`tools/gen_assets.py` converts the fonts, icons and art to LVGL C in
`boards/shields/nice_view_eye/generated/`. It also writes previews of
both displays to `docs/`, drawn with the same glyphs and icons. Run it after
you change a file in `assets/`:

```sh
make assets  # the same as: uv run --locked tools/gen_assets.py
```

### Pixel editor

![The pixel editor with the frames of the eye art](docs/editor.png)

The 1-bit pixel editor runs in your browser. Use one of these:

- Open it online at <https://matthewwalk.github.io/nice-view-eye/>.
- Download `pixel-editor.html` from the
  [latest release](https://github.com/matthewwalk/nice-view-eye/releases/latest)
  and open it.
- In a clone of this repo, run `make editor`.

It has a pen, an eraser, a selection that you can move, undo, zoom, animation
frames with onion skin, a duration for each frame, and a 1x preview that plays
the animation. It opens and saves PNG and animated GIF files. In Chrome and
Edge, Save writes back to the file that you opened. Other browsers download
the file.

See [docs/pixel-editor.md](docs/pixel-editor.md) for the steps to change the
eye art, the shortcuts and the file formats.

### Fonts

All text uses Alkhemikal, a gothic pixel font, at its native 16 px size. A
font is a folder in `assets/fonts/` with a glyph sheet (`sheet.png`) and a
`font.toml`. `font.toml` gives the cell size, the baseline, the line metrics,
the space width, the credit, and `chars`: the characters of the cells in
reading order. The Alkhemikal sheet is 80 x 323 px, with cells of 16 x 17 px
and 5 cells for each row, and it has all of printable ASCII. Draw each
character from the left edge of its cell. Rows 0 to 11 of a cell are above
the baseline, and rows 12 to 15 are for descenders. The space has no cell.
If a cell is empty, the screen does not show its character.

## Credits

- [nice-view-gem](https://github.com/M165437/nice-view-gem) by Michael
  Schmidt-Voigt, MIT license. This module keeps its layout and most of its
  widgets.
- [Alkhemikal](https://www.dafont.com/alkhemikal.font) font by jeti,
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The glyphs in
  `assets/fonts/alkhemikal/sheet.png` come from it.
