# AGENTS.md

Operating guide for this repo for all agents: what the module is, how it is
built, and the conventions.

## What this repo is

nice!view eye is a ZMK module. It supplies the `nice_view_eye`
shield, a custom status screen for the nice!view display (a Sharp memory
LCD, 160 x 68 px, 1 bit per pixel). It is a fork of
[nice-view-gem](https://github.com/M165437/nice-view-gem) and keeps most of
its layout and widgets.

The screen is a framework: `assets/layout.toml` places widgets, images and
text labels in boxes, and a user changes the screen with no C change, or with
one new widget file. The default layout:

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
- **Tests:** pytest with Playwright (`tests/`). uv installs the pinned
  packages. The browser tests use the Google Chrome of the computer.
- **Tools:** only uv is needed (and Google Chrome for `make test`). The
  Makefile pins the versions.

## Key commands

```bash
# The Makefile has these as `make assets`, `make format` and `make test`.
# `make editor` serves the repo on 127.0.0.1 and opens
# tools/pixel_editor.html. `make` alone lists the targets.
# docs/pixel-editor.md is the user guide for the editor: change it when you
# change the editor's controls.
#
# A push to main that changes tools/pixel_editor.html publishes it on GitHub
# Pages (.github/workflows/pages.yml). A pushed v* tag makes a GitHub release
# with the editor attached as pixel-editor.html (.github/workflows/release.yml).

# Regenerate the generated C and the README previews after you change a file
# in assets/ (a font, an icon, the art, assets.toml or layout.toml).
uv run --locked tools/gen_assets.py

# Format C code with the pinned clang-format (version in the Makefile).
find boards -name '*.[ch]' ! -path '*/generated/*' | xargs uvx clang-format@23.1.5 -i

# Run the tests (the pinned pytest command is in the Makefile).
make test

# Local firmware build from a ZMK checkout (west workspace). Build each half
# separately. The module path must be absolute.
west build -d build/left -b nice_nano//zmk -- \
  -DSHIELD="sofle_left nice_view_adapter nice_view_eye" \
  -DZMK_EXTRA_MODULES="/abs/path/to/nice-view-eye"
```

`make test` runs the tests in `tests/`. It needs uv and Google Chrome, and
it writes nothing into the repo. The tests cover:

- **The editor** (`tools/pixel_editor.html`): the Layout view (boxes,
  problems, undo, Save layout), the asset list (roles, new files, import),
  the Shrink and crop dialog, Pixels, and the dialogs. Each test opens the
  editor in headless Chrome from a local server. The server gives `tools/`
  of the worktree, and `assets/` and `docs/` of the last commit, so that
  art that is not committed yet does not change the result. The art for
  the Shrink and crop dialog is made with Pillow when the tests start.
- **The generator** (`tools/gen_assets.py`): `make assets` gives no change
  to the generated files (if this test fails, run `make assets`), each
  problem in the layout, the icons or the fonts stops the generator with
  its message, the default font, and the rule of a lit pixel (`to_1bit`).

Run `make test` after a change to the editor or to the generator. A change
to the firmware is verified when the firmware builds for both the central
and the peripheral half, and when the previews in `docs/` look correct.
The user's zmk-configs are sibling checkouts
(`../zmk-config-soflechocwireless`, `../corne-wireless-view-zmk-config`).
Their GitHub Actions also build the firmware.

## Architecture

### Layout, boxes and rotation

The display is landscape (160 x 68), but all drawing is in portrait (68 px
wide, 160 px tall). `assets/layout.toml` lists the boxes of each half.
Each box has a position and a size (x, y, w, h) in portrait px and is one
of these:

- **widget:** a draw function in `widgets/`, named with `WIDGET_DEFINE`
  (`widgets/widget.h`).
- **image:** an `[art]` role, an `lv_img` with frames that the generator
  stores already rotated. `widgets/image.c` plays a GIF.
- **text:** a fixed label in a font folder of `assets/fonts/` (`font`, by
  default the folder of `screen_font`).

`tools/gen_assets.py` checks the layout (boxes on the screen, no overlap,
known widgets and art, icons that fit) and writes `generated/layout.c`: the
`layout[]` table for each half and an `L8` canvas buffer for each text
and widget box. `LAYOUT_COUNT`, `LAYOUT_MAX_W` and `LAYOUT_MAX_H` are in
`generated/assets.h`.

`widgets/screen.c` makes a landscape canvas (h x w) for each box at
`(160 - y - h, x)`. To draw a box, it sets a hidden scratch canvas to w x h,
fills the background, calls the widget's draw function (or draws the text),
then `rotate_into()` (`widgets/util.c`) turns the result by 270 degrees into
the canvas of the box.

LVGL white is the dark background on the display, and LVGL black is a lit
pixel. `LVGL_BACKGROUND` and `LVGL_FOREGROUND` hide this and follow
`CONFIG_NICE_VIEW_WIDGET_INVERTED`. Always use these macros, not
`lv_color_white()` or `lv_color_black()`.

### Central and peripheral builds

Both halves compile all of `widgets/*.c` and `generated/*.c`, and
`struct status_state` (`widgets/util.h`) has the same fields in both. The
`layout[]` table of a half refers only to the widgets and art that it uses,
and the linker removes the rest (the eye art is not in the central
firmware). Only the listeners in `screen.c` and the code that reads ZMK
state are inside
`#if !IS_ENABLED(CONFIG_ZMK_SPLIT) || IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)`.

### Widget update flow

Each status (battery, output, layer, WPM, key, and the peripheral link) in
`screen.c` follows the same ZMK pattern:

1. `ZMK_DISPLAY_WIDGET_LISTENER` and `ZMK_SUBSCRIPTION` connect a ZMK event
   to a `*_get_state` function (it runs in the event context) and an
   `*_update_cb` function (it runs on the display work queue).
2. The update callback copies the state into `widget->state`.
3. It calls `redraw()` with the `STATE_*` part that changed. `redraw()`
   draws again each widget box whose `redraw_on` has that part. A widget
   with a `period_ms` also draws again on an `lv_timer`.

The widget files only draw. They do not subscribe to events.

### Assets

- The assets are in `assets/` at the top of the repo: fonts, icons and art.
  `assets/assets.toml` (the manifest) maps each role to its asset file.
- The widgets use assets only by role name (`screen_font`,
  `battery_icon_charging`, `output_icon_*`, `wpm_grid`,
  `profile_icon_active` and `_inactive`), declared in
  `generated/assets.h`. The layout uses art roles (`peripheral_art`) by name.
  To use another font or icon, change the manifest and run `make assets`. No
  C changes.
- `generated/` holds the output of `tools/gen_assets.py`: `assets.h`,
  `font_data.c`, `icon_data.c`, `art_data.c` and `layout.c`. Do not edit
  them. The generator also writes `docs/editor.json` (the widgets, their
  asset roles and the fonts) and `docs/widgets.png` (each widget at the
  size of a box that the editor adds), for the editor's Layout view. The
  editor reads and writes `assets/assets.toml` itself.
- The screen font is Alkhemikal (CC BY 4.0) for all of printable ASCII.
  Each generated font falls back to `LV_FONT_DEFAULT` (the LVGL default
  font of the build, `CONFIG_LV_FONT_DEFAULT_*`) for a character that it
  does not have.
- The font folder `default` is that LVGL default font (unscii 8). A text
  box can use it with no font data in the firmware. `layout.c` then has a
  `BUILD_ASSERT` that `CONFIG_LV_FONT_DEFAULT_UNSCII_8` is set.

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

## Words

`GLOSSARY.md` gives one word for each concept (half, box, role, asset,
view, pressed and the others) and the words to avoid. Use its words in
code, comments, docs and the editor. When you add a concept, add its word
to the glossary first.

## Deeper conventions (`.claude/rules/`)

Path-scoped rule files hold the detailed conventions. Read the ones that
match the files you change:

- `code-style.md`: C module design (small headers, `static` by default),
  types, constants, memory, includes and comments.
- `firmware.md`: C sources in the shield (LVGL 9, boxes, widgets, halves).
- `build-config.md`: Kconfig, `.conf`, overlay, CMake and module metadata.
- `art.md`: the asset pipeline and the generated files.

## Repository structure

```
/
├── boards/shields/nice_view_eye/
│   ├── custom_status_screen.c   # ZMK entry point: zmk_display_status_screen()
│   ├── widgets/                 # screen.c (both halves), widget.h, image.c, one file per widget
│   ├── generated/               # assets.h, the C data and layout.c (generated)
│   ├── CMakeLists.txt           # compiles widgets/ and generated/ for both halves
│   ├── Kconfig.shield, Kconfig.defconfig, *.conf, *.overlay, *.zmk.yml
├── zephyr/module.yml            # makes the repo a Zephyr module
├── .github/workflows/           # pages.yml (editor site), release.yml (v* tags)
├── Makefile                     # make assets, make editor, make format, make test
├── assets/
│   ├── assets.toml              # the manifest: role -> asset file
│   ├── layout.toml              # the boxes of each half: widgets, images, text
│   ├── fonts/alkhemikal/        # sheet.png + font.toml
│   ├── icons/                   # 1-bit PNG icons
│   └── art/                     # the art for image boxes (PNG or animated GIF)
├── GLOSSARY.md                  # the words for the screen, the assets and the editor
├── tools/gen_assets.py          # assets/ -> generated/ C, and the docs/ previews
├── tools/pixel_editor.html      # the editor: Layout view (layout.toml), Pixels view (the images)
├── tests/                       # pytest: the editor in headless Chrome, and the generator
└── docs/                        # previews and editor.json (generated), editor screenshots, pixel-editor.md
```
