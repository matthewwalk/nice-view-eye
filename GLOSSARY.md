# nice!view themes

The words for the status screen of the nice!view display, its assets and
the pixel editor. Use these words in code, comments, docs and the editor.

## Screen

**Half**:
The central or the peripheral keyboard half. Each half has its own layout.
_Avoid_: role, split role, side

**Box**:
A rectangle on the screen of a half, and what it shows: a widget or a text.
_Avoid_: placement, slot, region

**Kind**:
What a box shows: `widget` or `text`.
_Avoid_: type

**Widget**:
A box that draws live state, for example the battery level, or art. Its C
code names it, and its code and icons are in a widget folder.
_Avoid_: module, component

**Widget folder**:
A folder of `boards/shields/nice_view_themes/widgets/`: the C file of one or
more widgets, and their icons in its `assets/` folder.
_Avoid_: widget module, widget package

**Art box**:
A box of the `art` widget. It shows the art file that it names with `file`,
and it is the size of that file.
_Avoid_: image box, picture

**Text**:
A box that shows a fixed label in a font.
_Avoid_: label box, caption

**Theme**:
A complete look of the screen: the screen font and the layout, in a file
`themes/<theme>.toml`. `CONFIG_NICE_VIEW_THEMES_THEME` selects the theme of a
keyboard.
_Avoid_: profile (a Bluetooth profile), skin, style, preset

**Layout**:
The boxes of both halves of a theme.
_Avoid_: layout manifest, screen config

**Preview**:
The picture of the screen of a half that `make assets` draws from the layout.
_Avoid_: render, screenshot

**Lit pixel**:
A pixel that the display shows light. All other pixels are background.
_Avoid_: on pixel, black, white

## Assets

**Asset**:
A file that the firmware draws: a font sheet, an icon or art. All themes
share the assets.
_Avoid_: source, resource

**C name**:
The name of an icon or art in the generated C: the name of its widget
folder and its file name, for example `profiles_active` for
`widgets/profiles/assets/active.png` and `art_eye` for
`art/eye.gif`.
_Avoid_: role, asset name, key

**Icon**:
A PNG in the `assets/` folder of a widget folder, that the widget draws.
_Avoid_: sprite, glyph

**Art**:
A PNG or a GIF in `art/` at the top of the repo, that an art box shows.
Art can have frames.
_Avoid_: picture, animation

**Frame**:
One picture of art, with its duration.
_Avoid_: cell, step

**Duration**:
The time in ms that a frame stays on the display.
_Avoid_: delay, timing

**Font**:
A folder in `fonts/` with a sheet and its metrics.
_Avoid_: typeface

**Sheet**:
The picture that holds the glyphs of a font, one glyph in each cell.
_Avoid_: atlas, font image

**Cell**:
The fixed rectangle of one character on a sheet.
_Avoid_: tile, slot

**Glyph**:
The lit pixels of one character in its cell.
_Avoid_: letter, char

**Screen font**:
The font of the widgets and, by default, of the text boxes. A theme names
it with `font`, and the C code uses it as `screen_font`.
_Avoid_: main font, UI font

**Default font**:
The LVGL default font of the firmware (unscii 8). The font folder `default`
names it, and the firmware has it already.
_Avoid_: system font, built-in font

**Fallback font**:
The font that draws a character that a font does not have. It is the
default font.
_Avoid_: backup font

## State

**Active profile**:
The Bluetooth profile that the keyboard uses now. The other profiles are
inactive.
_Avoid_: enabled, selected, current profile

## Editor

**View**:
Layout or Pixels: the part of the editor on the screen.
_Avoid_: mode, tab

**Selected box**:
The box that the editor panel shows and that the keys move.
_Avoid_: active box, current box

**New file**:
An art file that the editor has but the repo does not have yet. Save
layout writes it into `art/`.
_Avoid_: pending file, staged file, upload

**Import**:
Make art from files outside the repo, through the Shrink and crop dialog.
_Avoid_: upload, convert

**Pixel size**:
The px of a file for one pixel of its art, for example 2 for art that is
drawn with 2 x 2 blocks.
_Avoid_: block size

**Shrink**:
The px of a file for one pixel of the result. A shrink equal to the pixel
size gives one display pixel for each art pixel.
_Avoid_: scale, zoom, downsample

**Problem**:
The reason that `make assets` refuses a box. A box with a problem is red.
_Avoid_: error, invalid, bad

**Enabled**:
Can be used now: an editor action that can run, or a Kconfig option that is
set to `y`.
_Avoid_: on, active, available

**Pressed**:
A toggle or a choice in the editor that is on now, for example the grid or
the view.
_Avoid_: on, checked, active
