---
paths:
  - "themes/**"
  - "fonts/**"
  - "art/**"
  - "boards/shields/nice_view_themes/widgets/**"
  - "tools/**"
  - "docs/themes/**"
  - "docs/themes.json"
  - "boards/shields/nice_view_themes/generated/**"
---

# Asset pipeline

- The assets are the icons of the widgets, the art and the fonts. All
  themes share them. All images are 1-bit, white is a lit pixel, drawn in
  portrait as they look on the display. A pixel is lit when its alpha is
  128 or more and the brightest of R, G and B is 128 or more, so a color
  such as red is lit: `to_1bit` in the generator and `isLit` in the pixel
  editor use the same rule. Keep them in step.
- A widget folder `boards/shields/nice_view_themes/widgets/<folder>/` holds
  the C file of its widgets and its icons, PNG files in `assets/`. The C
  code uses an icon by its C name `<folder>_<file name>` (for example
  `profiles_active` for `widgets/profiles/assets/active.png`), which
  `generated/assets.h` declares. The name of each file is part of a C name:
  a-z, 0-9 and `_`, from a letter. A new icon: add the PNG to the folder,
  run `make assets`, then use its C name in the widget.
- `art/` at the top of the repo holds the art: PNG files (one frame) or
  animated GIFs, of any size. A theme names them, so they are next to
  `fonts/` and not in the folder of the `art` widget. Two art files must not have
  one name with two extensions (`eye.png` and `eye.gif`), because both are
  `art_eye` in C. The generator stores each art rotated by 90 degrees
  clockwise for the landscape panel: each different frame once, then a
  `struct art` with the frames and their durations (ms) in play order.
  `widgets/art/art.c` steps through the frames with an `lv_timer` if
  `CONFIG_NICE_VIEW_THEMES_ANIMATION` is enabled. Each 68 x 126 frame is about
  1.1 KB of flash.
- A theme is a file `themes/<theme>.toml` (a name of a-z, 0-9 and `_`, the
  value of `CONFIG_NICE_VIEW_THEMES_THEME`). It has `font`, the font folder of
  the widgets (the screen font, `screen_font` in C), and the boxes of each
  half in `central = [...]` and `peripheral = [...]` (portrait px). Keep
  each box on one line: the Layout view of the pixel editor reads the file
  line by line, and it writes only the lines of the boxes that it adds or
  changes. An art box is `{ widget = "art", file = "<file>", x, y, w, h }`,
  and it is the size of its file.
- The generator stops if a box is off the 68 x 160 screen, if two boxes of
  one half overlap, if a widget, an art file or a font does not exist, if an
  art box is not the size of its file, if `file` is on a box that is not an
  art box, if the icons of a widget do not fit in its box where the C draws
  them (`check_widget_icons`), or if a key of the theme is not `font`,
  `central` or `peripheral`. The generator builds each theme, and stops on
  the first problem with `themes/<theme>.toml:` before the message.
- `tools/gen_assets.py` writes the assets of all themes in
  `generated/` (`assets.h`, `font_data.c`, `icon_data.c`, `art_data.c`),
  the layout of each theme in `generated/<theme>/` (`layout.c` and
  `layout.h`), `docs/themes/<theme>/` (`central.png`, `peripheral.png`,
  `widgets.png` and `editor.json`) for each theme, and `docs/themes.json`
  (the themes and the default). It removes the output of a theme that has
  no file any more. Do not edit these files by hand. Run `make assets`
  (`uv run --locked tools/gen_assets.py`) and commit the assets, the themes
  and the output together.
- The `editor.json` of a theme gives the editor's Layout view what it
  cannot read in the theme file: the widgets with their folders and icons
  (repo paths), the art files, the fonts with their `font.toml` metrics and
  sheets, the font of the theme (`text_font`), the smallest box of each
  widget (`widget_min_sizes`, which `check_widget_icons` also uses), the
  size of the first box of each widget in the layout (`size`, the size of a
  box that the editor adds, so that it shows the preview) and `shot`, where
  `widgets.png` shows the widget at `size`, else at `min`. With
  `widgets.png` the editor shows a widget that no box of the layout has. A
  new widget, icon, art file or font shows in the editor after
  `make assets`. The editor draws text from the font sheets as `Font.draw`
  does: if you change how the generator draws text, change `makeFont` and
  `textBits` in `tools/pixel_editor.html` to match.
- The editor opens the default theme of `docs/themes.json`, and its Theme
  select opens another. Its Save layout writes the theme file and the new
  art files. Files that the user picks from outside the art folder go
  through the Shrink and crop dialog (`shrinkDialog`, also for File > Open
  image and in Pixels). It starts at the pixel size of the art
  (`pixelSize`), shrinks each cell to 1 px (`shrinkFrame`, lit when the Ink
  % of the cell is lit), and can crop and trim the empty border. The result
  is a new art file (a GIF for more than one frame, else a PNG) with a C
  name (`cName`, `freeStem`): the editor keeps it in memory, Edit opens it,
  and Save layout writes it into `art/`.
- Each folder in `fonts/` is a font, with a name of a-z, 0-9 and `_` (it is
  part of a C name). The generator compiles each font as `font_<folder>`,
  and the linker removes a font that the layout does not use. A `text` box
  names its font folder with `font`, and the default is the font of the
  theme.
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
  already: `fonts/default` is `LV_FONT_DEFAULT` (unscii 8). The generator
  does not compile it. A text box or a theme in it uses the C expression of
  `lvgl`, and the previews and the editor draw it from its sheet (copied
  from the LVGL font, each glyph at its LVGL offset). Its `kconfig` option
  goes into `layout.c` as a `BUILD_ASSERT` for each half that uses the
  font, so a build with another default font stops.
- Text in a box has its baseline `line_height - base_line` px below the
  top of the box: 12 px for Alkhemikal (16 - 4), 11 px for Pixel Operator
  Mono (13 - 2). A text can use 1 px more than the box width, for
  the space after its last glyph: so a right-aligned text ends at the right
  edge of the box. A font with other metrics moves the text. Then change the
  boxes of each theme.
- `profiles/assets/active.png` and `inactive.png` must be the same size,
  and five of them with a 3 px gap must fit in the `profiles` box.
  `PROFILE_GAP` is in both `widgets/profiles/profiles.c` and
  `gen_assets.py`, `SQUARE_GAP` (4 px) is in both
  `widgets/profiles_squares/profiles_squares.c` and `gen_assets.py`,
  `BOLT_SPACE` is in both `widgets/battery/battery.c` and `gen_assets.py`,
  `NEEDLE_INNER` is in both `widgets/wpm/wpm.c` and `gen_assets.py`, and
  the `SKULL_*_GAP` constants are in both
  `widgets/profiles_skulls/profiles_skulls.c` and `gen_assets.py`. Change
  each pair together.
- The `profiles_skulls` widget places its icons from their sizes: a column
  for each profile, `inactive.png` width - 1 px apart, profiles 1, 3 and 5
  in the top row, and `indicator.png` above the active skull.
  `skull_places` in the generator places them as the C does.
  `check_skull_icons` stops the generator if two icons overlap for any
  active profile, because an icon also draws its unlit px.
- The charging bolt of `battery` sits on the baseline of the screen font
  (`line_height - base_line` px below the top of the box), so it moves with
  the font of the theme. `min_battery` stops the generator if it is taller.
- The `wpm_gauge` icon is the sweep of the needle: the pivot is below its
  middle column, the tip reaches the top row (straight up) and the left
  and right edges (at the ends of the scale). `gauge_needle` in the
  generator places the needle as the C does, and `min_wpm_gauge` stops the
  generator if the needle goes off the icon.
- The `output` icons are the full badge (24 x 15 px, the lit plate
  included). The widget centers them in its box.
- The previews draw from the layout with the same glyphs and icons that go
  into the C. Each widget has a function in `PREVIEWS` that draws sample
  data in its box as the C does. If you change how a widget draws, change
  its preview function to match. A widget with no preview function shows as
  the outline of its box. A widget preview skips a character that the
  screen font does not have (`strict=False`), because the firmware draws
  it from the fallback font.
- The C images use `LV_COLOR_FORMAT_I1` with a two-color palette. The palette
  bytes switch on `CONFIG_NICE_VIEW_WIDGET_INVERTED`, so the images invert
  with the rest of the screen.
- The script needs only Pillow and Python 3.11 or later (`tomllib`). Its
  PEP 723 header declares them, and `tools/gen_assets.py.lock` pins them.
  After you change the header, run `uv lock --script tools/gen_assets.py`.
  Do not add a `pyproject.toml` or more dependencies.
