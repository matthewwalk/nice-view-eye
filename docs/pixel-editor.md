# Pixel editor

![The pixel editor with the 21 frames of the eye art](editor.png)

`tools/pixel_editor.html` is a 1-bit pixel editor with animation frames. Use
it to draw the peripheral art and the icons in `assets/`. It is one HTML file
and it has no dependencies.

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

All three are the same editor. In Chrome and Edge, Save writes back to the
file that you opened. Other browsers download the file.

## The window

- **Toolbar** (top): the canvas size, the file buttons, the tools, the frame
  buttons, the view toggles and the zoom.
- **Canvas** (center): the selected frame. White is a lit pixel and black is
  the background, as on the display.
- **Preview** (right): the selected frame at 1x and 2x. The 1x preview is the
  real size on the display. Below it are Play, the duration of the selected
  frame, and a list of the shortcuts.
- **Frame strip** (bottom): one thumbnail for each frame, with its number and
  its duration, for example `2: 40 ms`. Click a thumbnail to select the frame.

The title at the top right shows the selected frame and the file name, for
example `frame 2/21 eye.gif`.

## Change the eye art

1. Run `make editor`.
2. Click **Open** (Cmd+O) and select `assets/art/eye.gif`. The canvas takes
   the size of the image, 68 x 126 px.
3. Select a frame and draw on it. See [Draw](#draw).
4. Set the duration of each frame in the **ms** field.
   See [Frames and timing](#frames-and-timing).
5. Click **Play** (Space) to see the animation in the preview.
6. Click **Save** (Cmd+S). In Chrome and Edge this writes back to
   `assets/art/eye.gif`. Other browsers download the file. Then you must move
   it to `assets/art/` yourself.
7. Run `make assets`. Then look at `docs/peripheral.png` and build the
   firmware.

To use a new file name, click **Save as** (Shift+Cmd+S) and change
`peripheral_art` in `assets/assets.toml` to the new path.

## Draw

| Control | Shortcut | What it does |
| --- | --- | --- |
| Pen | B | Left drag sets pixels. |
| Eraser | E | Left drag clears pixels. |
| Right drag | | Uses the other tool, so you can draw and erase without a change of tool. |
| Select | S | Drag to select an area. Drag inside the area to move it. |
| Undo / Redo | Cmd+Z / Shift+Cmd+Z | |

With a selection:

- The arrow keys move it 1 px. Shift with an arrow key moves it 8 px.
- Cmd+A selects all of the frame. Esc ends the selection.
- Delete clears the pixels in the selection.

To center the art, press Cmd+A and move the art with the arrow keys.

## Frames and timing

| Control | Shortcut | What it does |
| --- | --- | --- |
| + Copy | N | Adds a copy of the selected frame after it. The copy gets the same duration. |
| + Blank | | Adds an empty frame after the selected frame. |
| < Move / Move > | Shift+Left / Shift+Right | Moves the selected frame in the strip. |
| Delete | | Deletes the selected frame. The last frame stays. |
| Left / Right | | Selects the previous or next frame. |
| Onion | O | Shows the previous frame in blue under the selected frame. |
| ms | | The duration of the selected frame, from 10 to 65530 ms. |

Each frame stays on the display for its duration. A long duration makes a
pause. In `eye.gif`, frame 1 (990 ms) and frame 21 (1440 ms) hold the open
eye, and the frames between them are 30 to 60 ms each. To add a step to the
animation, select a frame, press N, and change the copy.

The onion skin of frame 1 is the last frame, so you can see where the loop
starts again.

## View

| Control | Shortcut |
| --- | --- |
| Grid on or off | G |
| Zoom in / out | + / - |
| Fit the canvas to the window | 0 or **Fit** |
| Zoom at the cursor | Cmd+wheel or pinch |
| Pan | Scroll |

## Size and file format

Set the width and height in the toolbar. Then click **New** for a blank
canvas, or **Resize** to keep the pixels (from the top left).

| Image | Size |
| --- | --- |
| Peripheral art | the size of its box in the layout, 68 x 126 px now |
| Output icons (the signal badge) | 24 x 15 px, the size of the `output` box |
| Bluetooth profile icons | at most 11 px wide, and both icons the same size |

If you change the size of an image, also change `w` and `h` of its box in
`assets/layout.toml`.

The file name sets the format:

- **GIF**: Open reads all frames and their durations. Save writes a 1-bit
  animated GIF that loops. GIF durations are in steps of 10 ms. Use a GIF for
  animated art.
- **PNG**: the frames side by side in one strip, each one W x H px. A strip
  with one frame is a plain image. Open reads a PNG as frames when it is H px
  tall and its width is a multiple of W. Other PNGs open as one frame at
  their own size. A PNG does not keep the durations. Use a PNG for still art
  and for the icons.

## Layout mode

![Layout mode with the central layout](editor-layout.png)

Layout mode places the boxes of `assets/layout.toml`: what shows where on
the display. Click **Layout** (L) to go into it and again to go back to the
pixels.

1. Run `make editor` and press L. The editor opens the layout of the repo.
   To save in place in Chrome or Edge, click **Open repo** (Cmd+O) and
   select the `nice-view-eye` folder. In other browsers, Open repo reads the
   folder, and Save downloads `layout.toml`.
2. Click **Central** (C) or **Peripheral** (P).
3. Drag a box to move it, or select it and use the arrow keys.
4. Click **Save** (Cmd+S). Save changes only the `x` and `y` values of the
   boxes that moved, so your comments stay.
5. Run `make assets`. Then look at `docs/central.png` and
   `docs/peripheral.png`, and build the firmware.

| Control | Shortcut | What it does |
| --- | --- | --- |
| Drag | | Moves a box, in whole pixels. |
| Arrow keys | | Move the selected box 1 px. Shift with an arrow key moves it 8 px. |
| Tab / Shift+Tab | | Selects the next or previous box. Esc selects none. |
| Undo / Redo | Cmd+Z / Shift+Cmd+Z | |
| Boxes list | | Click a row to select its box. |

Each box shows its part of `docs/central.png` or `docs/peripheral.png`, so
it looks as on the display. These previews come from the layout at the last
`make assets`, so run `make assets` before you open the layout if you
changed `layout.toml` by hand.

A red box is off the screen or overlaps another box. The status bar and the
boxes list give the reason. Save is not possible while a box is red, because
`make assets` would stop.

To add or remove a box, or to change its size, change `assets/layout.toml`
in a text editor. Keep each placement on one line: Layout mode reads and
writes the file one line at a time.
