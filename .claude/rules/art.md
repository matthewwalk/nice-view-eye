---
paths:
  - "assets/**"
  - "tools/**"
  - "docs/*.png"
  - "docs/editor.json"
  - "boards/shields/nice_view_eye/generated/**"
---

# Asset pipeline

- `assets/` holds the assets: `fonts/<name>/` (a glyph sheet and its
  `font.toml`), `icons/*.png` and `art/*.png`. All images are 1-bit, white
  is a lit pixel, drawn in portrait as they look on the display. A pixel is
  lit when its alpha is 128 or more and the brightest of R, G and B is 128
  or more, so a color such as red is lit: `to_1bit` in the generator and
  `isLit` in the pixel editor use the same rule. Keep them in step.
- `assets/assets.toml` (the manifest) maps each role to its asset file. The C code uses only the
  role names (`screen_font`, `output_icon_bt`, `profile_icon_active`,
  `peripheral_art` and the others), so a new asset file needs only a change in
  the manifest. Do not name an asset after its file in C.
- A new role: add it to the manifest, run the generator, then use the name
  in a widget. `generated/assets.h` declares every role in the manifest.
- `assets/layout.toml` places the widgets, images and text of each half in
  boxes (portrait px). Keep each box on one line: the Layout view of
  the pixel editor reads the file line by line, and it writes only the lines
  of the boxes that it adds or changes. The generator stops
  if a box is off the 68 x 160 screen, if two boxes of one half overlap, if
  a widget or art role does not exist, if an image box is not the size of
  the image, if a widget's icons do not fit in its box where the C draws
  them (`check_widget_icons`), or if a section is not `central` or
  `peripheral`.
- `tools/gen_assets.py` writes `generated/assets.h`, `font_data.c`,
  `icon_data.c`, `art_data.c`, `layout.c`, `docs/*.png` and
  `docs/editor.json`. Do not edit these files by hand. Run `make assets` (`uv run --locked tools/gen_assets.py`) and
  commit the assets, the manifests and the output together.
- `docs/editor.json` gives the editor's Layout view what it cannot read in
  the manifests: the widgets, the fonts with their `font.toml` metrics, the
  smallest box of each widget (`widget_min_sizes`, which
  `check_widget_icons` also uses), the size of the first box of each widget
  in the layout (`size`, the size of a box that the editor adds, so that it
  shows the preview), the asset roles of each widget (each
  role that its `.c` file names) and `shot`, where `docs/widgets.png`
  shows the widget at `size`, else at `min`. With `docs/widgets.png` the
  editor shows a widget that no box of the layout has. A new widget or font shows in the editor
  after `make assets`. The editor draws text from the font sheets as
  `Font.draw` does: if you change how the generator draws text, change
  `makeFont` and `textBits` in `tools/pixel_editor.html` to match.
- The editor reads `assets/assets.toml` for the icon and art files, and its
  Save writes the lines of the roles that it renames, points at another
  file or adds, and removes the lines of the roles that it removes. Keep
  each role on one line (`role = "path"`) under its `[section]`. A role
  that a widget names in C keeps its name in the editor. Files that the
  user picks from outside the repo go through the Shrink and crop dialog
  (`shrinkDialog`, also for File > Open image and in Pixels). It starts at
  the pixel size of the art (`pixelSize`), shrinks each cell to 1 px
  (`shrinkFrame`, lit when the Ink % of the cell is lit), and can crop and
  trim the empty border. The result is a new file (a GIF for more than one
  frame, else a PNG): the editor keeps it in memory, Edit opens it, and
  Save layout writes it into `assets/<section>/`.
- Each folder in `assets/fonts/` is a font, with a name of a-z, 0-9 and
  `_` (it is part of a C name). A `text` box names its font folder with
  `font`, and the default is the folder of `screen_font`. The generator
  compiles each `[fonts]` role, and `font_<folder>` for a font that only
  text boxes use. A `[fonts]` role must point to a folder in `assets/fonts/`.
- A font folder holds `sheet.png` and `font.toml`. `font.toml` gives the
  name, author, license and URL (they go into the generated C), the cell
  size, the columns, the baseline row, the LVGL `line_height` and
  `base_line`, the space advance and `chars`, the characters of the cells
  in reading order. Draw each glyph from the left edge of its cell. The
  advance width is the width of the ink plus 1 px, or `advance` (px) for
  each character of a monospace font. An empty cell leaves its
  character out of the font. The generated font then falls back to
  `LV_FONT_DEFAULT` (`.fallback` in `Font.to_c`), the LVGL default font of
  the build (unscii 8 in the ZMK default config). The fallback is for live
  text (key names, layer names). A `text` box must have all of its glyphs
  in its own font: the generator and the editor stop on a missing glyph.
- A font with `lvgl` in its `font.toml` is a font that the firmware has
  already: `assets/fonts/default` is `LV_FONT_DEFAULT` (unscii 8). The
  generator does not compile it. A text box in it uses the C expression of
  `lvgl`, and the previews and the editor draw it from its sheet (copied
  from the LVGL font, each glyph at its LVGL offset). A `[fonts]` role
  cannot point at it. Its `kconfig` option goes into `layout.c` as a
  `BUILD_ASSERT` for each half with a text box in the font, so a build with
  another default font stops.
- Text in a box has its baseline 12 px below the top of the box (line
  height 16, base line 4). A text can use 1 px more than the box width, for
  the space after its last glyph: so a right-aligned text ends at the right
  edge of the box. A font with other metrics moves the text. Then change the
  boxes in `layout.toml`.
- `profile_icon_active` and `profile_icon_inactive` must be the
  same size, and five of them with a 3 px gap must fit in the `profiles`
  box. `PROFILE_GAP` is in both `widgets/profile.c` and `gen_assets.py`,
  `BOLT_SPACE` is in both `widgets/battery.c` and `gen_assets.py`, and
  the `SKULL_*_GAP` constants are in both `widgets/profile_skulls.c` and
  `gen_assets.py`. Change each pair together.
- The `profiles_skulls` widget places its icons from their sizes: a column for
  each profile, `skull_icon_inactive` width - 1 px apart, profiles 1, 3
  and 5 in the top row, and `profile_indicator` above the active skull.
  `skull_places` in the generator places them as the C does.
  `check_skull_icons` stops the generator if two icons overlap for any
  active profile, because an icon also draws its unlit px.
- The `output_icon_*` icons are the full badge (24 x 15 px, the lit plate
  included). The widget centers them in its box.
- An `[art]` role can be a PNG (one frame) or an animated GIF, of any size.
  The generator stores it rotated by 90 degrees clockwise for the landscape
  panel: each different frame once, then a `struct art` with the frames and
  their durations (ms) in play order. An `image` box in the layout shows it,
  and `widgets/image.c` steps through the frames with an `lv_timer` if
  `CONFIG_NICE_VIEW_EYE_ANIMATION` is enabled. Each 68 x 126 frame is about
  1.1 KB of flash.
- The previews draw from the layout with the same glyphs and icons that go
  into the C. Each widget has a function in `PREVIEWS` that draws sample
  data in its box as the C does. If you change how a widget draws, change
  its preview function to match. A widget with no preview function shows as
  the outline of its box. A widget preview skips a character that
  `screen_font` does not have (`strict=False`), because the firmware draws
  it from the fallback font.
- The C images use `LV_COLOR_FORMAT_I1` with a two-color palette. The palette
  bytes switch on `CONFIG_NICE_VIEW_WIDGET_INVERTED`, so the images invert
  with the rest of the screen.
- The script needs only Pillow and Python 3.11 or later (`tomllib`). Its
  PEP 723 header declares them, and `tools/gen_assets.py.lock` pins them.
  After you change the header, run `uv lock --script tools/gen_assets.py`.
  Do not add a `pyproject.toml` or more dependencies.
