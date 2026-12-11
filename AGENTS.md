# AGENTS.md

Operating guide for this repo for all agents: what the module is, how it is
built, and the conventions.

## What this repo is

nice!view themes is a ZMK module. It supplies the `nice_view_themes`
shield, a custom status screen for the nice!view display (a Sharp memory
LCD, 160 x 68 px, 1 bit per pixel). It is a fork of
[nice-view-gem](https://github.com/M165437/nice-view-gem) and keeps most of
its layout and widgets.

The screen is a framework: a theme (a file `themes/<theme>.toml`) gives
the font of the widgets and a layout that places widgets and text labels in
boxes. Each widget is a folder with its C file and its icons, and the `art`
widget shows a PNG or an animated GIF. A user changes the screen with no C
change, or with one new widget folder. `CONFIG_NICE_VIEW_THEMES_THEME` selects
the theme, and its default is in `Kconfig.defconfig`. The generator writes
`docs/themes/README.md`, the gallery with the previews and the
`description` of each theme.

The repo has no firmware build of its own. A user's zmk-config pulls it in
through `config/west.yml` and builds it with the keyboard (see the README).

## Tech stack

- **Firmware:** C on ZMK, which runs on Zephyr. ZMK pins the Zephyr and LVGL
  revisions in `app/west.yml` of `zmkfirmware/zmk`. The code uses the LVGL 9
  API (`lv_canvas_init_layer`, `lv_draw_sw_rotate`, `LV_COLOR_FORMAT_I1`),
  not the LVGL 8 API that older nice!view examples use.
- **Module wiring:** `zephyr/module.yml` sets `board_root: .`, so Zephyr finds
  the shield in `boards/shields/nice_view_themes/`.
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

# Regenerate the generated C and the README previews after you change a
# theme, a font, an icon or the art.
uv run --locked tools/gen_assets.py

# Format C code with the pinned clang-format (version in the Makefile).
find boards -name '*.[ch]' ! -path '*/generated/*' | xargs uvx clang-format@23.1.5 -i

# Run the tests (the pinned pytest command is in the Makefile).
make test

# Local firmware build from a ZMK checkout (west workspace). Build each half
# separately. The module path must be absolute.
west build -d build/left -b nice_nano//zmk -- \
  -DSHIELD="sofle_left nice_view_adapter nice_view_themes" \
  -DZMK_EXTRA_MODULES="/abs/path/to/nice-view-themes"
```

`make test` runs the tests in `tests/`. It needs uv and Google Chrome, and
it writes nothing into the repo. The tests cover:

- **The editor** (`tools/pixel_editor.html`): the Layout view (boxes,
  problems, undo, Save layout), the asset list (art boxes, new art,
  import), the Shrink and crop dialog, Pixels, and the dialogs. Each test
  opens the editor in headless Chrome from a local server.
- **The generator** (`tools/gen_assets.py`): `make assets` gives no change
  to the generated files (if this test fails, run `make assets`), each
  problem in the layout, the icons or the fonts stops the generator with
  its message, the default font, and the rule of a lit pixel (`to_1bit`).

The tests do not use the themes, the art or the default theme of the repo.
`tests/conftest.py` makes a fixture repo: `tools/` and `boards/` of the
worktree, the widget folders and the fonts of the last commit, and the
themes and the art of `tests/fixtures/`. The generator runs on it once, and
the editor tests open it. Thus a new theme, new art or new icons do not
change the tests. Only the `make assets` test reads the real repo.

A test checks behavior that can break. It does not check that a theme, a
file or an icon exists, or how many of them there are. Make expected
values from the fixture files (for example the size of an icon), not
from fixed numbers.

Run `make test` after a change to the editor or to the generator. A change
to the firmware is verified when the firmware builds for both the central
and the peripheral half, and when the previews in `docs/` look correct.
The user's zmk-configs are sibling checkouts
(`../zmk-config-soflechocwireless`, `../corne-wireless-view-zmk-config`).
Their GitHub Actions also build the firmware.

## Architecture

### Layout, boxes and rotation

The display is landscape (160 x 68), but all drawing is in portrait (68 px
wide, 160 px tall). A theme file lists the boxes of each half. Each box
has a position and a size (x, y, w, h) in portrait px and is one of these:

- **widget:** a draw function in a widget folder of `widgets/`, named with
  `WIDGET_DEFINE` (`src/widget.h`).
- **art box:** the `art` widget with `file`, an `lv_img` with frames that
  the generator stores already rotated. `widgets/art/art.c` plays a GIF.
- **text:** a fixed label in a font folder of `fonts/` (`font`, by default
  the font of the theme).

`tools/gen_assets.py` checks the layout of each theme (boxes on the
screen, no overlap, known widgets and art, icons that fit) and writes
`generated/<theme>/layout.c`: the `layout[]` table for each half, an `L8`
canvas buffer for each text and widget box, and `screen_font`.
`LAYOUT_COUNT`, `LAYOUT_MAX_W` and `LAYOUT_MAX_H` are in
`generated/<theme>/layout.h`.

### Themes

The ZMK build cannot run the generator (its image has no Pillow), so the
repo has the generated C. `CMakeLists.txt` compiles `src/`, all widget
folders, the assets in `generated/` and the layout in
`generated/<CONFIG_NICE_VIEW_THEMES_THEME>/`, and adds those folders to the
include path. CMake stops with the list of the themes if the theme has no
`layout.h`. The default theme is the default of `NICE_VIEW_THEMES_THEME` in
`Kconfig.defconfig`. The generator reads it for `docs/themes.json`, and the
editor opens that theme first.

A theme names only the widgets, the art and the fonts of its boxes. The
icons belong to their widget, so a theme does not list them, and two
themes can use different widgets with no change to the other theme.

`src/screen.c` makes a landscape canvas (h x w) for each box at
`(160 - y - h, x)`. To draw a box, it sets a hidden scratch canvas to w x h,
fills the background, calls the widget's draw function (or draws the text),
then `rotate_into()` (`src/util.c`) turns the result by 270 degrees into
the canvas of the box.

LVGL white is the dark background on the display, and LVGL black is a lit
pixel. `LVGL_BACKGROUND` and `LVGL_FOREGROUND` hide this and follow
`CONFIG_NICE_VIEW_WIDGET_INVERTED`. Always use these macros, not
`lv_color_white()` or `lv_color_black()`.

### Central and peripheral builds

Both halves compile all widget folders and the generated C, and
`struct status_state` (`src/util.h`) has the same fields in both. The
`layout[]` table of a half refers only to the widgets, art and fonts that
it uses, and the linker removes the rest (art that only the peripheral
shows is not in the central firmware). Only the listeners in `screen.c` and the code that reads ZMK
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

- The icons of a widget are PNG files in `widgets/<folder>/assets/`. The
  widget uses each one by its C name `<folder>_<file name>`
  (`battery_charging`, `output_bt`, `wpm_grid`, `profiles_active`), and
  the font of the theme as `screen_font`. To change an icon, change its
  file and run `make assets`. No C changes.
- What a theme names is at the top of the repo: the art in `art/` (PNG or
  animated GIF), which an art box names with `file`, and the fonts, the
  folders of `fonts/`. What the C code of a widget names (its icons) is in
  its widget folder.
- `generated/` holds the output of `tools/gen_assets.py`: the assets of
  all themes (`assets.h`, `font_data.c`, `icon_data.c`, `art_data.c`), and
  the layout of each theme in `generated/<theme>/` (`layout.c`,
  `layout.h`). Do not edit them. The generator also writes
  `docs/themes/<theme>/editor.json` (the widgets with their icons, the art
  files and the fonts) and `widgets.png` (each widget at the size of a box
  that the editor adds), for the editor's Layout view, and
  `docs/themes.json` (the themes and the default). The editor reads and
  writes the theme file itself.
- A theme names its screen font, a folder of `fonts/`. The `font.toml` of
  each font gives its author and license. Each generated font falls back to `LV_FONT_DEFAULT` (the LVGL default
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

## Docs

Describe how the repo works, not what it holds today. Do not list the
themes, the art or the fonts in prose: the gallery
(`docs/themes/README.md`) lists the themes, the folders list the rest, and
a list in prose goes out of date with each new theme. Give at most one
example, and pick one that is not likely to change. The README widget
table and the credits are the exceptions: change them when you add a
widget or a third-party asset.

## Words

`GLOSSARY.md` gives one word for each concept (half, box, widget folder, asset,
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

## Skills (`.claude/skills/`)

- `add-widget`: the steps to add a widget, from the draw function to the
  firmware build of both halves. Follow it when you add a widget.

## Repository structure

```
/
├── boards/shields/nice_view_themes/
│   ├── custom_status_screen.c   # ZMK entry point: zmk_display_status_screen()
│   ├── src/                     # screen.c (both halves), widget.h, util.c
│   ├── widgets/<folder>/        # one folder per widget: <folder>.c and its icons in assets/
│   ├── generated/               # assets.h and the C data of the assets (generated)
│   ├── generated/<theme>/       # layout.c and layout.h of each theme (generated)
│   ├── CMakeLists.txt           # compiles src/, widgets/, generated/ and generated/<theme>/
│   ├── Kconfig.shield, Kconfig.defconfig, *.conf, *.overlay, *.zmk.yml
├── zephyr/module.yml            # makes the repo a Zephyr module
├── .github/workflows/           # pages.yml (editor site), release.yml (v* tags)
├── Makefile                     # make assets, make editor, make format, make test
├── themes/<theme>.toml          # a theme: the font of the widgets and the boxes of each half
├── fonts/<folder>/              # a font: sheet.png + font.toml (default: the LVGL default font)
├── art/                         # the art for art boxes (PNG or animated GIF)
├── GLOSSARY.md                  # the words for the screen, the assets and the editor
├── tools/gen_assets.py          # themes, fonts, art and icons -> generated/ C, and the docs/themes/ previews
├── tools/pixel_editor.html      # the editor: Layout view (the theme file), Pixels view (the images)
├── tests/                       # pytest: the editor in headless Chrome, and the generator
└── docs/                        # themes/ and themes.json (generated), editor screenshots, pixel-editor.md
```
