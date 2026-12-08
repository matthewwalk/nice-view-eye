---
paths:
  - "assets/**"
  - "tools/**"
  - "docs/*.png"
  - "boards/shields/nice_view_eye/generated/**"
---

# Asset pipeline

- `assets/` holds the sources: `fonts/<name>/` (a glyph sheet and its
  `font.toml`), `icons/*.png` and `art/*.png`. All images are 1-bit, white
  is a lit pixel, drawn in portrait as they look on the display.
- `assets/assets.toml` maps each role to a source. The C code uses only the
  role names (`screen_font`, `output_icon_bt`, `bt_indicator_icon_enabled`,
  `peripheral_art` and the others), so a new source needs only a change in
  the manifest. Do not name an asset after its source in C.
- A new role: add it to the manifest, run the generator, then use the name
  in a widget. `generated/assets.h` declares every role in the manifest.
- `tools/gen_assets.py` writes `generated/assets.h`, `font_data.c`,
  `icon_data.c`, `art_data.c` and `docs/*.png`. Do not edit these files by
  hand. Run `make assets` (`uv run --locked tools/gen_assets.py`) and
  commit the sources and the output together.
- A font folder holds `sheet.png` and `font.toml`. `font.toml` gives the
  name, author, license and URL (they go into the generated C), the cell
  size, the columns, the baseline row, the LVGL `line_height` and
  `base_line`, the space advance and `chars`, the characters of the cells
  in reading order. Draw each glyph from the left edge of its cell. The
  advance width is the width of the ink plus 1 px. An empty cell leaves its
  character out of the font, and the font has no fallback.
- The widgets place text so that the baseline is 12 px below the y that
  they give (line height 16, base line 4). A font with other metrics moves
  the text. Then change the y values in the widgets and in the previews.
- `bt_indicator_icon_enabled` and `bt_indicator_icon_disabled` must be the
  same size, and five of them with a 3 px gap must fit in 68 px.
  `PROFILE_GAP` and `PROFILE_ROW` are in both `widgets/profile.c` and
  `gen_assets.py`. Change them together.
- `peripheral_art` is 68 px wide and at most 126 px tall. The top 34 rows of
  the screen are for the sig and bat rows. The generator stores the art
  rotated by 90 degrees clockwise for the landscape panel, and
  `PERIPHERAL_ART_OFFSET_X` in `assets.h` places it.
- `peripheral_art` can be a PNG (one frame) or an animated GIF. The generator
  writes each different frame once, then `peripheral_art_frames` and
  `peripheral_art_durations` (ms) in play order, and
  `PERIPHERAL_ART_FRAME_COUNT`. `widgets/art.c` steps through them with an
  `lv_timer` if `CONFIG_NICE_VIEW_EYE_ANIMATION` is on. Each frame is
  about 1.1 KB of flash.
- The previews draw with the same glyphs and icons that go into the C. If
  you change the layout in C, change `draw_top`, `preview_central` or
  `preview_peripheral` in the script to match.
- The C images use `LV_COLOR_FORMAT_I1` with a two-color palette. The palette
  bytes switch on `CONFIG_NICE_VIEW_WIDGET_INVERTED`, so the images invert
  with the rest of the screen.
- The script needs only Pillow and Python 3.11 or later (`tomllib`). Its
  PEP 723 header declares them, and `tools/gen_assets.py.lock` pins them.
  After you change the header, run `uv lock --script tools/gen_assets.py`.
  Do not add a `pyproject.toml` or more dependencies.
