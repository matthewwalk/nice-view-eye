---
paths:
  - "art/**"
  - "tools/**"
  - "docs/*.png"
  - "boards/shields/nice_view_eldritch/assets/eldritch.*"
  - "boards/shields/nice_view_eldritch/assets/images.c"
  - "boards/shields/nice_view_eldritch/assets/profile_eyes.c"
---

# Art pipeline

- `art/eye.png` is the source. It is 1-bit, 68 px wide and at most 126 px
  tall, drawn in portrait as it looks on the display: white is a lit pixel,
  black is the background. The top 34 rows of the screen are for the SIG
  and BAT rows, so the art starts below them.
- `art/bt_indicator_eye_open.png` and `art/bt_indicator_eye_closed.png` are
  the sources of the profile eyes. They are 1-bit and the same size, and
  five of them with a 3 px gap must fit in 68 px. `PROFILE_GAP` and
  `PROFILE_ROW` are in both `widgets/profile.c` and `gen_art.py`. Change
  them together.
- `tools/gen_art.py` writes `assets/eldritch.c`, `assets/eldritch.h`,
  `assets/profile_eyes.c`, `docs/peripheral.png` and `docs/central.png`. Do
  not edit these files by hand. Run `uv run --with pillow tools/gen_art.py`
  and commit the source and the output together.
- `art/font.png` is the source of the screen font (Alkhemikal by jeti,
  CC BY 4.0). It is 80 x 323 px: the characters of `CHARS` in `gen_font.py`
  (all of printable ASCII but the space) in cells of 16 x 17 px, 5 cells for
  each row, with the baseline under row 11 of a cell. The space has no cell
  (`SPACE_ADV`). The font has no fallback, so an empty cell leaves its
  character off the screen. The font has one sparse character map, so a new
  character needs only a cell and an entry in `CHARS`.
  `tools/gen_font.py` writes `assets/gothic_lower.c`. Run
  `uv run --with pillow tools/gen_font.py`, then `gen_art.py`, and commit the
  sheet and both outputs together.
- The previews use the real font (`assets/gothic_lower.c`) and icons (`assets/images.c` and
  `assets/profile_eyes.c`), which the script parses from the C sources.
  After a change to a font, the icons or the layout of the top canvas, run
  the script so the README images stay correct. If you change the layout
  in C, change `draw_top` or `preview_central` in the script to match.
- The C image uses `LV_COLOR_FORMAT_I1` with a two-color palette. The palette
  bytes switch on `CONFIG_NICE_VIEW_WIDGET_INVERTED`, so the art inverts with
  the rest of the screen.
- The script stores the art rotated by 90 degrees clockwise, ready for the
  landscape panel. `ELDRITCH_OFFSET_X` in `eldritch.h` places it.
- The script needs only Pillow. Do not add a `pyproject.toml` or more
  dependencies for this one script.
