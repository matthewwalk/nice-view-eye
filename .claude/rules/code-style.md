---
paths:
  - "boards/shields/nice_view_themes/**/*.c"
  - "boards/shields/nice_view_themes/**/*.h"
---

# C style guide

`firmware.md` has the rules for LVGL, widgets, boxes and halves. This
file has the general rules for the design of the C code.

## Module design

A module (a `.c` file and its `.h`) exists to hide something. Its header must
be much smaller than the code that it hides. The interface is more than the
function prototypes: it includes the call order, the error modes and the
Kconfig options that it needs.

- Make each function and each file-scope variable `static`. Put a name in a
  header only because a different file calls it.
- Compare the number of names that a header declares with the number of
  lines that the `.c` file hides. If the two are almost the same, the
  interface *is* the implementation.
- The header is the interface. Keep it short, so that a reader can read the
  interface without the `.c` file. In the `.c` file, put the `static` helpers
  first and the public functions (or the `WIDGET_DEFINE`) at the end, so that
  no forward declarations are necessary.
- Prefer one function that owns a sequence to several functions that each
  caller must call in the correct order. A fixed call order belongs inside
  the module, not at each call site. For example, a widget calls only its draw
  function, and `screen.c` does the scratch canvas, the fill, the rotation and
  the invalidation.
- Apply the deletion test before you add a module. If the complexity goes
  away when you delete the module, it only passes calls through. If the
  complexity comes back in several callers, the module is necessary. A header
  that only includes other headers fails this test.
- Do not add a file under about 60 lines unless it hides a real decision. A
  widget is the exception: one widget folder (its C file and its icons) is
  the unit that a user adds, and the build finds it in `widgets/`.
- Keep the flow apart from the mechanics. A listener callback or an init
  function must read as the steps that it does, with a named call for each
  step.

## Types

- Use the fixed-width integer types (`uint8_t`, `int32_t`) where the size is
  important, and use the types of the LVGL API (`int32_t` for coordinates)
  where you call it.
- Make a pointer `const` when the function does not change the data, as for
  `const struct status_state *` in a draw function.
- Use an `enum` for a set of related values (the `STATE_*` parts, the
  box kinds), not a group of `#define`s.

## Configuration and constants

- Get each user option from Kconfig through `IS_ENABLED(CONFIG_...)` or the
  `CONFIG_` value. Do not write a fixed value in place of an option.
- Positions and sizes on the screen come from the layout of the theme
  through the box `w` and `h`. Do not write a screen position in C.
- If a C constant must have the same value as a constant in
  `tools/gen_assets.py` (for example `BOLT_SPACE`), give both the same name
  and write a comment at each that names the other.
- Find errors at build time, not at run time. The generator checks the
  layout. Use `BUILD_ASSERT` for a condition that the compiler can check.

## Memory

- Do not allocate memory from the heap. Make buffers `static`, with a size
  that is known at compile time, as the canvas buffers in
  `generated/<theme>/layout.c` are.
- Keep LVGL objects to the minimum. The LVGL memory pool is small
  (`LV_Z_MEM_POOL_SIZE`, see `build-config.md`).

## Includes

- Put all `#include` lines at the top of the file: the C library, then
  Zephyr and LVGL, then ZMK, then the local headers.
- Include the headers that the file uses. Do not depend on a header that
  another header includes by chance.
- Start each header with `#pragma once`.

## Errors and logging

- A draw function must not fail. If a value is out of range, show a default
  (`output.c` leaves its box empty for an unknown transport). Do not stop the
  display thread.
- If you must log, use the Zephyr logging API (`LOG_MODULE_DECLARE` with the
  ZMK module, and `LOG_DBG` or `LOG_WRN`). Do not use `printk`.

## Comments

- A comment at a function or a struct states its contract and the reason for
  it, not the mechanics. Use one line when one line is sufficient.
- Use `/* */` comments, as the code does now.
- Write an inline comment only where the code cannot explain itself: a
  choice that is not obvious, or a limit that the reader must not break.
- Do not write history or process in a comment ("changed from X", "now uses
  Y", "as requested"). The git log is the history. When you change code,
  delete the comments that are no longer correct.

## Dependencies

- Do not add a Zephyr module or a library. ZMK supplies Zephyr and LVGL at
  the revisions that it pins.
- Before you use a ZMK or LVGL function for the first time, read its
  definition at the pinned revision (see `AGENTS.md`).

## Tools

`.clang-format` (LLVM base, 4-space indent, 100 columns) formats the C code
with the clang-format version that the Makefile pins (`make format`). Do not
change that version as a side effect of other work. Do not format or edit the
files in `generated/`.
