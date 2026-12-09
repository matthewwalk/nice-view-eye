# AGENTS.md

Operating guide for this repo for all agents: what the module is, how it is
built, and the conventions.

## What this repo is

nice!view eye is a ZMK module. It supplies the `nice_view_eye`
shield, a custom status screen for the nice!view display (a Sharp memory
LCD, 160 x 68 px, 1 bit per pixel). It is a fork of
[nice-view-gem](https://github.com/M165437/nice-view-gem) and keeps most of
its layout and widgets.

- **Central half:** signal, battery, last key name, WPM chart, Bluetooth
  profiles (as eyes), and layer name.
- **Peripheral half:** signal, battery, and an eye that blinks
  (`peripheral_art`, an animated GIF in `assets/art/`).

The repo has no firmware build of its own. A user's zmk-config pulls it in
through `config/west.yml` and builds it with the keyboard (see the README).

## Tech stack

- **Firmware:** C on ZMK, which runs on Zephyr. ZMK pins the Zephyr and LVGL
  revisions in `app/west.yml` of `zmkfirmware/zmk`. The code uses the LVGL 9
  API (`lv_canvas_init_layer`, `lv_draw_sw_rotate`, `LV_COLOR_FORMAT_I1`),
  not the LVGL 8 API that older nice!view examples use.
- **Module wiring:** `zephyr/module.yml` sets `board_root: .`, so Zephyr finds
  the shield in `boards/shields/nice_view_eye/`.
- **Asset pipeline:** Python 3.11+ with Pillow (`tools/gen_assets.py`). The
  script declares its dependency inline (PEP 723), and uv runs it from
  `tools/gen_assets.py.lock`. There is no `pyproject.toml`.
- **Format:** `.clang-format` (LLVM base, 4-space indent, 100 columns), run
  as a pinned clang-format through `uvx`.
- **Tools:** only uv is needed. The Makefile pins the versions.

## Key commands

```bash
# The Makefile has these as `make assets` and `make format`. `make editor`
# serves the repo on 127.0.0.1 and opens tools/pixel_editor.html. `make`
# alone lists the targets. docs/pixel-editor.md is the user guide for the
# editor: change it when you change the editor's controls.
#
# A push to main that changes tools/pixel_editor.html publishes it on GitHub
# Pages (.github/workflows/pages.yml). A pushed v* tag makes a GitHub release
# with the editor attached as pixel-editor.html (.github/workflows/release.yml).

# Regenerate the generated C and the README previews after you change a file
# in assets/ (a font, an icon, the art or assets.toml).
uv run --locked tools/gen_assets.py

# Format C code with the pinned clang-format (version in the Makefile).
find boards -name '*.[ch]' ! -path '*/generated/*' | xargs uvx clang-format@23.1.5 -i

# Local firmware build from a ZMK checkout (west workspace). Build each half
# separately. The module path must be absolute.
west build -d build/left -b nice_nano//zmk -- \
  -DSHIELD="sofle_left nice_view_adapter nice_view_eye" \
  -DZMK_EXTRA_MODULES="/abs/path/to/nice-view-eye"
```

There are no tests. A change is verified when the firmware builds for both
the central and the peripheral half, and when the previews in `docs/` look
correct. The user's zmk-configs are sibling checkouts
(`../zmk-config-soflechocwireless`, `../corne-wireless-view-zmk-config`).
Their GitHub Actions also build the firmware.

## Architecture

### Screen layout and rotation

The display is landscape (160 x 68), but all drawing is in portrait (68 px
wide, 160 px tall). Each section is a 68 x 68 `L8` canvas. The code draws in
portrait, then `rotate_canvas()` (`widgets/util.c`) rotates the canvas by
270 degrees. The central screen has three canvases (top, middle, bottom) at
the offsets in `widgets/util.h`. The peripheral screen has one canvas (top)
and the art as an `lv_img`, which `gen_assets.py` stores already rotated.

LVGL white is the dark background on the display, and LVGL black is a lit
pixel. `LVGL_BACKGROUND` and `LVGL_FOREGROUND` hide this and follow
`CONFIG_NICE_VIEW_WIDGET_INVERTED`. Always use these macros, not
`lv_color_white()` or `lv_color_black()`.

### Central and peripheral builds

`CMakeLists.txt` selects the source files by split role. `screen.c`,
`keyname.c`, `layer.c`, `profile.c` and `wpm.c` compile only for the central
(or a keyboard that is not split). `screen_peripheral.c`, `art.c` and
`generated/art_data.c` compile only for the peripheral. `struct status_state`
(`widgets/util.h`) has different fields for each role. Code that is shared
must compile in both configurations.

### Widget update flow

Each status (battery, output, layer, WPM, key) in `screen.c` and
`screen_peripheral.c` follows the same ZMK pattern:

1. `ZMK_DISPLAY_WIDGET_LISTENER` and `ZMK_SUBSCRIPTION` connect a ZMK event
   to a `*_get_state` function (it runs in the event context) and an
   `*_update_cb` function (it runs on the display work queue).
2. The update callback copies the state into `widget->state`.
3. It redraws the whole canvas that shows that state (`draw_top`,
   `draw_middle` or `draw_bottom`): fill the background, draw each widget,
   rotate.

The `widgets/*.c` files (other than the two screen files) only draw. They do
not subscribe to events.

### Assets

- The sources are in `assets/` at the top of the repo: fonts, icons and art.
  `assets/assets.toml` maps each role to a source.
- The widgets use assets only by role name (`screen_font`,
  `battery_icon_charging`, `output_icon_*`, `wpm_grid`,
  `bt_indicator_icon_enabled` and `_disabled`, `peripheral_art`), declared
  in `generated/assets.h`. To use another font or icon, change the manifest
  and run `make assets`. No C changes.
- `generated/` holds the output of `tools/gen_assets.py`: `assets.h`,
  `font_data.c`, `icon_data.c` and `art_data.c`. Do not edit them.
  `CMakeLists.txt` compiles them, and `art_data.c` only for the peripheral.
- The screen font is Alkhemikal (CC BY 4.0) for all of printable ASCII. It
  has no fallback font.

## Upstream references

ZMK and LVGL are not vendored in this repo. Before you write or change a
call into a ZMK or LVGL API, read its definition at the revision that ZMK
pins. Do not write the call from memory, because the LVGL 8 and 9 APIs are
different and most examples online use LVGL 8.

- ZMK source: `gh api repos/zmkfirmware/zmk/contents/<path>`. Useful paths:
  - `app/include/zmk/display.h` for `ZMK_DISPLAY_WIDGET_LISTENER`.
  - `app/boards/shields/nice_view/` for the upstream nice!view shield and its
    widgets. Compare with it when you change the Kconfig or the overlay.
  - `app/west.yml` for the pinned Zephyr and LVGL revisions.
- nice-view-gem (the upstream of this fork):
  <https://github.com/M165437/nice-view-gem>
- ZMK docs:
  - Displays: <https://zmk.dev/docs/features/displays>
  - Display configuration (`CONFIG_ZMK_DISPLAY_*`):
    <https://zmk.dev/docs/config/displays>
  - Modules: <https://zmk.dev/docs/features/modules> and
    <https://zmk.dev/docs/development/module-creation>
  - Local builds: <https://zmk.dev/docs/development/local-toolchain/build-flash>
  - Shields: <https://zmk.dev/docs/development/hardware-integration/new-shield>
- LVGL docs: <https://docs.lvgl.io/>. Select the 9.x version that ZMK pins.

## Deeper conventions (`.claude/rules/`)

Path-scoped rule files hold the detailed conventions. Read the ones that
match the files you change:

- `firmware.md`: C sources in the shield (LVGL 9, rotation, split roles).
- `build-config.md`: Kconfig, `.conf`, overlay, CMake and module metadata.
- `art.md`: the asset pipeline and the generated files.

## Repository structure

```
/
├── boards/shields/nice_view_eye/
│   ├── custom_status_screen.c   # ZMK entry point: zmk_display_status_screen()
│   ├── widgets/                 # screen.c (central), screen_peripheral.c, one file per widget
│   ├── generated/               # assets.h and the C data (generated)
│   ├── CMakeLists.txt           # selects sources by split role
│   ├── Kconfig.shield, Kconfig.defconfig, *.conf, *.overlay, *.zmk.yml
├── zephyr/module.yml            # makes the repo a Zephyr module
├── .github/workflows/           # pages.yml (editor site), release.yml (v* tags)
├── Makefile                     # make assets, make editor, make format
├── assets/
│   ├── assets.toml              # role -> source (font, icons, art)
│   ├── fonts/alkhemikal/        # sheet.png + font.toml
│   ├── icons/                   # 1-bit PNG icons
│   └── art/                     # the peripheral art (PNG or animated GIF)
├── tools/gen_assets.py          # assets/ -> generated/ C, and the docs/ previews
├── tools/pixel_editor.html      # 1-bit editor for the images and the font sheet
└── docs/                        # previews (generated), editor.png, pixel-editor.md
```
