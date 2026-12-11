---
name: add-widget
description: Add a widget to the nice!view screen (a new widget folder, or a new WIDGET_DEFINE in a widget folder that exists). Use when asked to add, make or port a widget.
---

# Add a widget

A widget is a draw function in a widget folder. These steps make the
firmware, the generator, the editor and the docs know it. Read
`.claude/rules/firmware.md` and `.claude/rules/art.md` before step 1. They
hold the rules that each step uses.

## Steps

1. **Draw function.** Make `boards/shields/nice_view_themes/widgets/<folder>/<folder>.c`
   with the draw function and `WIDGET_DEFINE` (README "Add a widget" has an
   example). Put a widget that is a variant of a widget that exists (other
   icons, other case) in the folder of that widget. Done when the function
   draws in `w` x `h` from (0, 0) with the helpers of `src/util.h`.
2. **State.** If the widget shows state that `struct status_state` does not
   have, add the field, the `STATE_*` part and the listener in `src/screen.c`
   as `firmware.md` tells. Read the ZMK event at the revision that ZMK pins
   (AGENTS.md "Upstream references"). Done when `redraw_on` names each part
   that the widget shows.
3. **Icons.** Put the icons in `widgets/<folder>/assets/` and use their C
   names. Draw each fixed shape in an icon, not in C.
4. **Smallest box.** If the widget draws icons, add a `min_<name>` function
   to `MIN_SIZES` in `tools/gen_assets.py`. It places the icons as the C
   does and stops the generator with a message when the icons break a rule
   of the widget. Give each number that the C and the generator share the
   same name in both, with a comment at each that names the other.
5. **Preview.** Add a function to `PREVIEWS` that draws sample state as the
   C draws it.
6. **Tests.** For each `SystemExit` in `min_<name>`, add a case to `CASES`
   in `tests/test_gen_assets.py`. The case changes a fixture theme or an
   icon and matches the message. Add the widget to a theme in
   `tests/fixtures/themes/` only when a case needs a box of it.
7. **Docs.** Add a row to the widget table of the README. If the widget
   adds a concept, add its word to `GLOSSARY.md`.
8. **Verify.** Run `make assets`, `make format` and `make test`. Put the
   widget in a theme on a scratch copy and build the firmware for the
   central and the peripheral half (AGENTS.md "Key commands").

Done when `make test` passes, both halves build, and the preview in
`docs/themes/<theme>/widgets.png` looks as the widget does on the display.
