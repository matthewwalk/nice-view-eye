---
paths:
  - "boards/shields/nice_view_eye/**/*.c"
  - "boards/shields/nice_view_eye/**/*.h"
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

## Widgets and boxes

- A widget is a draw function with the signature of `struct widget` in
  `widgets/widget.h`, and a `WIDGET_DEFINE(name, draw, redraw_on, period_ms)`
  at the start of a line (the generator finds the names there).
- A widget draws in portrait from (0, 0), the top left of its box, and stays
  inside `w` x `h`. It must not know where its box is: `assets/layout.toml`
  gives the position, and the box can move. Scale or center the drawing in
  `w` and `h`, as `wpm.c` and `profile.c` do.
- A widget draws only its state and its icons. Do not draw a fixed shape (a
  plate, a frame) in C: put it in the icon, so the icon file shows all of
  the pixels.
- Do not rotate or fill the background in a widget. `screen.c` does both.
- `redraw_on` names the `STATE_*` parts that the widget shows. A listener
  in `screen.c` calls `redraw()` with the part that it changed, and only
  those boxes draw again. A redraw of all boxes costs time on the display
  thread.
- If you change how a widget draws, change its `PREVIEWS` function in
  `tools/gen_assets.py` to match.

## Widget listeners

- A `*_get_state(const zmk_event_t *eh)` function must accept `eh == NULL`.
  The listener calls it with `NULL` once at init.
- The listener keeps only the newest state until the display work queue runs.
  If a state is short-lived (a key press that a release follows), keep it in a
  `static` in `*_get_state`, as `key_status_get_state` does.
- New state: add a field to `struct status_state` (`widgets/util.h`), a
  `STATE_*` part to `widgets/widget.h`, and a listener in `screen.c`.

## Split roles

- `struct status_state` has the same fields for both roles, and both roles
  compile all widget files. A widget that reads central-only state shows
  defaults on the peripheral.
- Put the listeners and the ZMK calls that exist only for one role inside
  `#if !IS_ENABLED(CONFIG_ZMK_SPLIT) || IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)`.
- After a change, build both halves. A change that builds for the central can
  fail for the peripheral.

## Style

- Format with `.clang-format`. Do not format the files in `generated/`
  (`tools/gen_assets.py` output).
- Use assets only by their role names from `generated/assets.h` (see
  `assets/assets.toml`). Do not declare an image or a font in a widget.
- One file for each widget (or for a small group, as `wpm.c`), with its
  draw functions `static` and its `WIDGET_DEFINE` at the end.
