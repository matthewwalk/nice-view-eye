---
paths:
  - "boards/shields/nice_view_eldritch/**/*.c"
  - "boards/shields/nice_view_eldritch/**/*.h"
---

# Firmware (C, ZMK, LVGL 9)

## LVGL

- Use the LVGL 9 API at the revision that ZMK pins. Read the definition before
  you call a function. LVGL 8 names, for example `lv_canvas_draw_rect` and
  the `LV_IMG_CF_*` color formats, do not compile in LVGL 9.
- Draw on a canvas only through the helpers in `widgets/util.c`
  (`canvas_draw_rect`, `canvas_draw_text`, `canvas_draw_line`,
  `canvas_draw_img`). Each helper opens and closes a canvas layer.
- Use `LVGL_BACKGROUND` and `LVGL_FOREGROUND` for colors. They follow
  `CONFIG_NICE_VIEW_WIDGET_INVERTED`.

## Coordinates

- Draw in portrait on a 68 x 68 canvas: x goes across the short side of the
  display, y goes along the long side. `rotate_canvas()` turns the result
  for the landscape panel. Every draw function must end with
  `rotate_canvas(canvas)`.
- The central screen places its three canvases with `BUFFER_OFFSET_MIDDLE`
  and `BUFFER_OFFSET_BOTTOM` (`widgets/util.h`). If you change a section's
  height, change these offsets and the preview in `tools/gen_assets.py`
  together.

## Widget listeners

- A `*_get_state(const zmk_event_t *eh)` function must accept `eh == NULL`.
  The listener calls it with `NULL` once at init.
- The listener keeps only the newest state until the display work queue runs.
  If a state is short-lived (a key press that a release follows), keep it in a
  `static` in `*_get_state`, as `key_status_get_state` does.
- The update callback must redraw only the canvas that shows the changed
  state. A redraw of the full screen costs time on the display thread.

## Split roles

- A new widget file goes in `CMakeLists.txt` under the correct role branch.
- Put fields that only one role uses inside the existing
  `#if !IS_ENABLED(CONFIG_ZMK_SPLIT) || IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)`
  block of `struct status_state`.
- After a change, build both halves. A change that builds for the central can
  fail for the peripheral.

## Style

- Format with `.clang-format`. Do not format the files in `generated/`
  (`tools/gen_assets.py` output).
- Use assets only by their role names from `generated/assets.h` (see
  `assets/assets.toml`). Do not declare an image or a font in a widget.
- Keep the file layout of nice-view-gem (one file per widget, `draw_*_status`
  as the entry point), so later upstream fixes are easy to compare.
