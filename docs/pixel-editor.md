# Pixel editor

![The Layout view with the central layout and the output box selected](editor-layout.png)

`tools/pixel_editor.html` is the editor for the screen. It has two views:

- **Layout** (the start view) places the boxes of `assets/layout.toml`:
  what shows where on the display. Add, delete, move and resize the boxes,
  and open the art of a box.
- **Pixels** draws a 1-bit image with animation frames: the art and the
  icons in `assets/`.

It is one HTML file and it has no dependencies.

## Start the editor

Use one of these:

- **Online:** open <https://matthewwalk.github.io/nice-view-eye/>.
- **Download:** get `pixel-editor.html` from the
  [latest release](https://github.com/matthewwalk/nice-view-eye/releases/latest)
  and open it in a browser. It works offline.
- **In a clone of this repo:** run `make editor`. It serves the repo on this
  computer only and opens `tools/pixel_editor.html` in your browser. Stop it
  with Ctrl+C.

  ```sh
  make editor                    # serves on http://127.0.0.1:8000
  make editor EDITOR_PORT=8080   # use a different port
  ```

All three are the same editor. With `make editor`, Layout opens the layout
of the repo at once. Otherwise, click **Open repo** and select the
`nice-view-eye` folder, or click **Edit an image** to draw without a repo.

In Chrome and Edge, Save writes back to the file that you opened. Other
browsers download the file.

## The window

- **Menu bar** (top left): **File**, **Edit** and **View**. Each item shows
  its key. A menu shows only the items of the current view.
- **Layout | Pixels** selects the view. L also changes the view.
- **Tool groups**: the buttons that you use most, in labeled groups. Layout
  has **Half** and **Box**. Pixels has **Draw**, **Frame** and **Zoom**.
- **Status** (top right): the pixel under the pointer, the selected box or
  frame, and the file.
- **Side panel** (right): the details of the view, and **Keys**, a short
  list of the keys. Click **Keys** to close or open the list.

## Layout

1. Run `make editor`. Layout opens the layout of the repo. To save in place
   in Chrome or Edge, use **File > Open repo** (Cmd+O) and select the
   `nice-view-eye` folder. In other browsers, Open repo reads the folder,
   and Save downloads `layout.toml`.
2. Click **Central** (C) or **Peripheral** (P).
3. Click a box, or its row in **Boxes**. **Selected box** shows its kind,
   its name, and `x y w h`.
4. Change the boxes:
   - **Move:** drag the box, or use the arrow keys.
   - **Resize:** drag an edge or a corner, or use Alt with the arrow keys,
     or type `w` and `h`. An image box keeps the size of its art.
   - **Add:** click **Add** (A). Select the kind and the widget, the art, or
     the text and its font. The new box goes to the first free place. A
     widget gets its smallest size, an image the size of its art, and a text
     the size of the text.
   - **Delete:** click **Delete** (Delete).
   - **Change what it shows:** select another widget or art in the panel, or
     type another text. A text box also has a **font** (a folder of
     `assets/fonts/`) and `align`.
5. Click **File > Save layout** (Cmd+S).
6. Run `make assets`. Then look at `docs/central.png` and
   `docs/peripheral.png`, and build the firmware.

| Control | Key | What it does |
| --- | --- | --- |
| Drag | | Moves a box, in whole pixels. |
| Drag an edge or a corner | | Resizes the selected box. |
| Arrow keys | | Move the selected box 1 px. With Shift, 8 px. |
| Alt+Arrow keys | | Resize the selected box 1 px. With Shift, 8 px. |
| Add / Delete | A / Delete | Add a box, delete the selected box. |
| Edit art | Enter or double-click | Opens the first asset of the box in Pixels. |
| Tab / Shift+Tab | | Selects the next or previous box. Esc selects none. |
| Undo / Redo | Cmd+Z / Shift+Cmd+Z | |

A box shows its part of `docs/central.png` or `docs/peripheral.png`, so it
looks as on the display. These previews come from the layout at the last
`make assets`. A text box and an image box always show their font and art,
so a changed text shows at once. A new or resized widget box has a hatch
until you save and run `make assets`.

A red box is off the screen, overlaps another box, is too small for the
icons of its widget, is not the size of its art, or has a text that is wider
than the box or that has a character with no glyph. The status bar, the
panel and the boxes list give the reason. Save is not possible while a box
is red, because `make assets` would stop.

Save writes a new line for each new or changed box and removes the line of
each deleted box. All other lines, and your comments, stay as they are. Keep
each placement on one line: the editor reads the file one line at a time.

### Assets

**Assets of the box** in the side panel lists the asset files of the
selected box:

- an image box: its art, for example `peripheral_art` (`art/eye.gif`)
- a widget: each asset that its C file names, for example the four output
  badges. The widgets in one file (`wpm` and `wpm_chart`) share the list.
- a text box: the sheet of its font, for example `fonts/alkhemikal`

With no box selected, **Assets** lists all icons and art of
`assets/assets.toml`. Each row shows the role, the size of its file, an
**Edit** button and the file:

- **Edit** opens the file in Pixels. A double-click on a box, or Enter,
  opens its first file. The side panel of Pixels shows the asset, and
  **Back to layout** goes back. With **Open repo** in Chrome or Edge, Save
  writes back to the asset file.
- **The role name** of an art role, or of an icon that no widget uses, is a
  field: type a new name and press Enter. The image boxes of the role take
  the new name. A role that a widget names in C keeps its name.
- **The file** is a field: type the path of another PNG or GIF in
  `assets/` and press Enter. The image boxes of an art role take the size of
  the new file.
- **New asset** (Edit menu, or the button at the end of the list) adds an
  art or icon role. If `assets/art/<role>.png` (or `icons/`) exists, the
  role uses it. Otherwise a blank image of the size that you give opens in
  Pixels, and Save makes its file. Then add an image box for new art with
  **Add**.

An image box is the size of its art. A new **w** or **h** in the panel
opens the art in Pixels at the new canvas size. Save it there, and the box
takes the size.

**Save layout** writes `assets/layout.toml` and, if a role changed,
`assets/assets.toml`. Each file gets new lines only for what changed, and
your comments stay. The editor reads `assets/assets.toml` when it opens the
repo, so a role that you add there shows with no `make assets`.

A font sheet opens with its glyph grid: the lines of the cells, the
baseline of each cell in red, and the character of each cell at its top
left. The status bar shows the character under the pointer. Draw each glyph
from the left edge of its cell. G hides the grid.

After you save the art of an image box, Layout shows the new art at once. If
the art has a new size, its boxes take that size, and you must save the
layout. After you save a font sheet, the text boxes show the new glyphs at
once. The previews of the widgets change after `make assets`.

`make assets` writes the widgets, their asset roles and the fonts to
`docs/editor.json`. Run it after you add a widget or a font, so that the
editor knows about it.

## Pixels

![Pixels with the 21 frames of the eye art](editor.png)

- **Canvas** (center): the selected frame. White is a lit pixel and black is
  the background, as on the display.
- **Preview** (right): the selected frame at 1x and 2x. The 1x preview is the
  real size on the display. Below it are Play and the duration of the
  selected frame.
- **Frame strip** (bottom): one thumbnail for each frame, with its number and
  its duration, for example `2: 40 ms`. Click a thumbnail to select the frame.

### Change the eye art

1. Run `make editor`. In Chrome or Edge, use **File > Open repo** (Cmd+O)
   and select the `nice-view-eye` folder, so that Save writes back.
2. Click **Peripheral** (P) and double-click the eye. Pixels opens
   `assets/art/eye.gif` at its size, 68 x 126 px.
3. Select a frame and draw on it. See [Draw](#draw).
4. Set the duration of each frame in the **ms** field.
   See [Frames and timing](#frames-and-timing).
5. Click **Play** (Space) to see the animation in the preview.
6. Click **File > Save image** (Cmd+S). Other browsers download the file.
   Then you must move it to `assets/art/` yourself.
7. Run `make assets`. Then look at `docs/peripheral.png` and build the
   firmware.

To use a new file name, use **File > Save image as** (Shift+Cmd+S). Then
type the new path in the file field of `peripheral_art` in Layout, and save
the layout.

### Draw

| Control | Key | What it does |
| --- | --- | --- |
| Pen | B | Left drag sets pixels. |
| Eraser | E | Left drag clears pixels. |
| Right drag | | Uses the other tool, so you can draw and erase without a change of tool. |
| Select | S | Drag to select an area. Drag inside the area to move it. |
| Undo / Redo | Cmd+Z / Shift+Cmd+Z | In the **Edit** menu. |

With a selection:

- The arrow keys move it 1 px. Shift with an arrow key moves it 8 px.
- Cmd+A selects all of the frame. Esc ends the selection.
- Delete clears the pixels in the selection.

To center the art, press Cmd+A and move the art with the arrow keys.

### Frames and timing

| Control | Key | What it does |
| --- | --- | --- |
| + Copy | N | Adds a copy of the selected frame after it. The copy gets the same duration. |
| + Blank | | Adds an empty frame after the selected frame. |
| < / > | Shift+Left / Shift+Right | Moves the selected frame in the strip. |
| Delete | | Deletes the selected frame. The last frame stays. |
| Left / Right | | Selects the previous or next frame. |
| Onion skin | O | Shows the previous frame in blue under the selected frame. In the **View** menu. |
| ms | | The duration of the selected frame, from 10 to 65530 ms. |

Each frame stays on the display for its duration. A long duration makes a
pause. In `eye.gif`, frame 1 (990 ms) and frame 21 (1440 ms) hold the open
eye, and the frames between them are 30 to 60 ms each. To add a step to the
animation, select a frame, press N, and change the copy.

The onion skin of frame 1 is the last frame, so you can see where the loop
starts again.

### View

| Control | Key |
| --- | --- |
| Grid on or off | G |
| Zoom in / out | + / - |
| Fit the canvas to the window | 0 or **Fit** |
| Zoom at the cursor | Cmd+wheel or pinch |
| Pan | Scroll |

### Size and file format

**File > New image** asks for the width and height of a blank canvas.
**Edit > Canvas size** changes the size and keeps the pixels (from the top
left).

| Image | Size |
| --- | --- |
| Peripheral art | any size: its box in the layout takes the size of the art, 68 x 126 px now |
| Output icons (the signal badge) | at most the size of the `output` box, 24 x 15 px now |
| Bluetooth profile icons | both the same size, and five of them with 3 px between them fit in the `profiles` box |

The file name sets the format:

- **GIF**: Open reads all frames and their durations. Save writes a 1-bit
  animated GIF that loops. GIF durations are in steps of 10 ms. Use a GIF for
  animated art.
- **PNG**: one frame at the size of the image. Use a PNG for still art and
  for the icons.

An image with more than one frame saves only as a GIF. Save as offers a
`.gif` name, and a download gets a `.gif` name. Save of an asset with a PNG
file asks to save `<name>.gif` and to point the role at it. Then save the
layout.
