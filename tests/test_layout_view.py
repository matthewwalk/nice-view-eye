"""The Layout view of tools/pixel_editor.html, as `make editor` serves it."""

import tomllib

import pytest

from conftest import ART, FONT, FONT_NAME, THEME_FILE, Editor


@pytest.fixture
def ed(editor: Editor) -> Editor:
    editor.accept_confirm = False
    editor.goto()
    return editor


def rows(ed: Editor) -> list[str]:
    return ed.page.eval_on_selector_all("#boxList div", "(ds) => ds.map((d) => `${d.className.trim()}|${d.textContent}`)")


def row(ed: Editor, name: str) -> str:
    """The row of the first box with name in its text, or "" if no box has it."""
    return next((r for r in rows(ed) if name in r), "")


def layout_canvas(ed: Editor) -> dict:
    return ed.page.eval_on_selector(
        "#layoutCanvas", "(el) => { const r = el.getBoundingClientRect(); return { x: r.left, y: r.top, s: el.width / 68 }; }"
    )


def at(c: dict, x: float, y: float) -> tuple[float, float]:
    """The page point at the center of portrait pixel (x, y) of the layout canvas."""
    return c["x"] + (x + 0.5) * c["s"], c["y"] + (y + 0.5) * c["s"]


def status(ed: Editor) -> str:
    return ed.page.text_content("#status") or ""


def test_start_view_and_menus(ed: Editor) -> None:
    page = ed.page
    assert ed.js("() => document.body.classList.contains('layout')"), "Layout is the start view"
    assert len(rows(ed)) == 10, "central has 10 boxes, loaded without a picker"
    assert page.is_hidden("#editor") and page.is_hidden('[data-act="pen"]'), "pixel tools hidden in Layout"

    # Menus: open, items of this view only, Escape closes.
    page.click(".menu:nth-child(1) > button")
    assert page.is_visible('.menu.open [data-act="openRepo"]'), "File menu shows Open repo"
    assert page.is_hidden('.menu.open [data-act="saveAs"]'), "File menu hides the pixel Save as"
    page.hover(".menu:nth-child(2) > button")
    assert page.is_visible('.menu.open [data-act="addBox"]'), "hover moves to the Edit menu"
    page.keyboard.press("Escape")
    assert page.query_selector(".menu.open") is None, "Escape closes the menu"


def test_layout_grid(ed: Editor) -> None:
    # The Layout view has its own grid, off at the start: G or View > Grid shows it.
    page = ed.page
    s = ed.js("() => layout.scale")
    assert s >= 3, f"the test window gives a scale for the grid: {s}"
    pixel = "([x, y]) => [...lctx.getImageData(x, y, 1, 1).data].slice(0, 3).join()"
    # Rows 34 to 49 are empty in the central layout. x = 10 is a grid line, x = 34 the center line.
    line, center = [10 * s, 40 * s + s // 2], [34 * s, 40 * s + s // 2]
    dark = ed.js(pixel, line), ed.js(pixel, center)
    assert dark[0] == dark[1], f"no grid at the start: {dark}"
    assert ed.js("() => !layout.grid && state.grid"), "the Layout grid is off and the Pixels grid is on"

    page.keyboard.press("g")
    grid = ed.js(pixel, line), ed.js(pixel, center)
    assert ed.js("() => layout.grid && state.grid"), "G shows the Layout grid and does not change the Pixels grid"
    assert grid[0] != dark[0], f"a grid line: {dark[0]} -> {grid[0]}"
    assert grid[1] not in (dark[1], grid[0]), f"the center line has its own color: {grid}"
    assert ed.js("() => document.querySelector('.menu [data-act=\"grid\"]').classList.contains('pressed')"), (
        "View > Grid shows that the grid is on"
    )

    page.click('.menu:has([data-act="grid"]) > button')
    page.click('.menu.open [data-act="grid"]')
    assert ed.js("() => !layout.grid"), "View > Grid hides the grid"
    assert (ed.js(pixel, line), ed.js(pixel, center)) == dark, "with no grid the canvas is as at the start"


def test_edit_boxes_and_save(ed: Editor) -> None:
    page, mouse = ed.page, ed.page.mouse
    c = layout_canvas(ed)

    # Drag into an overlap, then undo.
    mouse.move(*at(c, 30, 56))
    mouse.down()
    mouse.move(*at(c, 30, 58), steps=3)
    mouse.up()
    assert row(ed, "keyname").startswith("cur bad"), f"drag makes keyname red: {row(ed, 'keyname')}"
    page.keyboard.press("ControlOrMeta+z")
    assert not any("bad" in r for r in rows(ed)), "undo removes the overlap"

    # Resize keyname from its right edge: 68 -> 60 px.
    mouse.move(c["x"] + 68 * c["s"] - 2, c["y"] + 58 * c["s"])
    assert page.eval_on_selector("#layoutCanvas", "(el) => el.style.cursor") == "ew-resize", "the right edge shows the resize cursor"
    mouse.down()
    mouse.move(c["x"] + 60 * c["s"] - 2, c["y"] + 58 * c["s"], steps=4)
    mouse.up()
    assert "0,50 60x16" in row(ed, "keyname"), f"edge drag resizes keyname: {row(ed, 'keyname')}"

    # Alt+Arrow resizes: layer h 15 -> 14.
    page.click("#boxList div:nth-child(10)")
    page.keyboard.press("Alt+ArrowUp")
    assert "68x14" in row(ed, "layer"), f"Alt+Up resizes layer: {row(ed, 'layer')}"

    # Properties: battery x = 27 goes off the screen and shows the problem.
    page.click("#boxList div:nth-child(4)")
    page.fill("#props .xywh input:nth-child(1)", "27")
    page.press("#props .xywh input:nth-child(1)", "Enter")
    page.click("#layoutStage", position={"x": 5, "y": 5})
    assert "bad" in row(ed, "battery"), f"x = 27 makes battery red: {row(ed, 'battery')}"
    page.click("#boxList div:nth-child(4)")
    assert "off the screen" in (page.text_content("#props") or ""), "the panel shows the problem"
    page.keyboard.press("ControlOrMeta+z")
    assert "bad" not in row(ed, "battery"), "undo puts battery back"

    # Add a text box, delete the WPM label.
    page.keyboard.press("a")
    page.select_option("#addKind", "text")
    page.fill("#addText", "HI")
    page.click('#addDialog button[value="ok"]')
    page.wait_for_function("() => document.querySelectorAll('#boxList div').length === 11")
    assert len(rows(ed)) == 11 and row(ed, "text HI"), f"Add puts a text box: {row(ed, 'text HI')}"
    page.click("#boxList div:nth-child(7)")
    assert row(ed, "text WPM").startswith("cur"), "WPM label selected"
    page.keyboard.press("Delete")
    assert row(ed, "text WPM") == "" and len(rows(ed)) == 10, "Delete removes the WPM label"

    # BAT -> bat draws from the font, and a long text is red.
    page.click("#boxList div:nth-child(3)")
    page.fill('#props input[type="text"]', "bat")
    page.press('#props input[type="text"]', "Enter")
    bat = ed.js("""() => { const b = selBox(); const t = textBits(layout.fonts[b.font], b.name, b.w, b.h, b.align);
      return { name: b.name, lit: t.bits ? t.bits.reduce((a, v) => a + v, 0) : -1 }; }""")
    assert bat["name"] == "bat" and bat["lit"] > 20, f'"bat" draws from the font ({bat["lit"]} lit px)'
    selects = page.eval_on_selector_all("#props select", "(ss) => ss.map((s) => s.value)")
    assert page.is_visible("#props select:nth-of-type(1)") and FONT in selects, "a text box has a font list"
    page.fill('#props input[type="text"]', "BATTERY")
    page.press('#props input[type="text"]', "Enter")
    page.click("#layoutStage", position={"x": 5, "y": 5})
    problem = ed.js("() => problems(curBoxes()).get(2)") or ""
    assert "bad" in row(ed, "BATTERY") and "px wide" in problem, f"a long text is red: {problem}"
    page.keyboard.press("ControlOrMeta+z")
    page.keyboard.press("ControlOrMeta+z")
    assert row(ed, "text BAT"), "undo puts BAT back"
    hi = ed.js("""() => { const b = curBoxes().find((x) => x.name === "HI");
      return [b.w, b.font, textBits(layout.fonts[b.font], "HI", b.w, b.h, "left").problem ?? "fits"]; }""")
    assert hi[1] == FONT and hi[2] == "fits", f"the new text box fits its text: {hi}"

    # Save: the changed lines only, the new box at the end of central.
    _, saved = ed.download(lambda: page.keyboard.press("ControlOrMeta+s"))
    a, b = (ed.site / THEME_FILE).read_text().split("\n"), saved.split("\n")
    removed = [line for line in a if line not in b]
    added = [line for line in b if line not in a]
    assert len(removed) == 3 and len(added) == 3, f"save changes 3 lines and adds 1:\nremoved {removed}\nadded {added}"
    hi_line = next((line for line in added if 'text = "HI"' in line), None)
    assert hi_line is not None and b.index(hi_line) < b.index("peripheral = ["), "the new box is in central"
    assert "Downloaded" in status(ed), "status tells to run make assets"


def test_text_draws_as_the_previews(ed: Editor) -> None:
    # The editor draws each text box from the font sheet as the generator does.
    same = ed.js("""() => HALVES.flatMap((half) => layout.boxes[half].filter((b) => b.kind === "text" && b.shot).map((b) => {
      const pv = layout.previews[half], p = pv.scale;
      const c = document.createElement("canvas");
      c.width = pv.img.width;
      c.height = pv.img.height;
      const ctx = c.getContext("2d");
      ctx.drawImage(pv.img, 0, 0);
      const d = ctx.getImageData(0, 0, c.width, c.height).data;
      const t = textBits(layout.fonts[b.font], b.name, b.w, b.h, b.align);
      let diff = 0;
      for (let y = 0; y < b.h; y++) for (let x = 0; x < b.w; x++) {
        const i = (((b.shot.y + y) * p + (p >> 1)) * c.width + (b.shot.x + x) * p + (p >> 1)) * 4;
        if ((d[i] > 128 ? 1 : 0) !== t.bits[y * b.w + x]) diff++;
      }
      return `${half} ${b.name}: ${diff}`;
    }))""")
    assert same and all(x.endswith(": 0") for x in same), f"the editor draws each text as the previews: {same}"


def test_open_assets_in_pixels(ed: Editor) -> None:
    page = ed.page
    c = layout_canvas(ed)

    # Open an asset from the art list, then go back.
    page.click("#boxList div:nth-child(2)")
    first = page.text_content("#artList .asset:nth-child(1) .name") or ""
    page.click("#artList .asset:nth-child(1) button")
    page.wait_for_function("() => document.body.classList.contains('pixels')")
    assert first.split("/")[-1] in status(ed) and first in (page.text_content("#assetInfo") or ""), (
        f"Pixels opens the first image of the output widget, {first}: {status(ed)}"
    )
    assert page.is_visible('[data-act="pen"]') and page.is_hidden('[data-act="addBox"]'), "pixel tools shown, layout tools hidden"
    page.click('#assetInfo [data-act="layoutView"]')
    assert ed.js("() => document.body.classList.contains('layout')"), "Back to layout"

    # The font sheet of a text box opens with its glyph grid.
    page.click("#boxList div:nth-child(1)")
    page.click("#artList .asset:nth-child(1) button")
    page.wait_for_function("() => document.body.classList.contains('pixels')")
    grid = ed.js("() => glyphGrid()?.name")
    font = tomllib.loads((ed.site / "fonts" / FONT / "font.toml").read_text())
    (cw, ch), x, y = font["cell"], 20, 5
    glyph = font["chars"][(y // ch) * font["columns"] + x // cw]
    e = page.eval_on_selector("#editor", "(el) => { const r = el.getBoundingClientRect(); return { x: r.left, y: r.top, s: el.width / W }; }")
    page.mouse.move(e["x"] + x * e["s"], e["y"] + y * e["s"])
    s = status(ed)
    assert grid == FONT_NAME and f"glyph {glyph}" in s and "sheet.png" in s, f"the font sheet shows its glyph grid: {s}"
    page.keyboard.press("l")

    # Double-click the art box on the peripheral: the GIF opens with its frames.
    page.keyboard.press("p")
    page.mouse.dblclick(*at(c, 34, 90))
    page.wait_for_function("() => document.body.classList.contains('pixels')")
    frames = len(page.query_selector_all("#frames .thumb"))
    assert ART in status(ed) and frames > 1, f"double-click opens {ART} ({frames} frames)"

    # Pixel menus and the size dialog.
    page.click(".menu:nth-child(2) > button")
    page.click('.menu.open [data-act="canvasSize"]')
    assert page.is_visible("#sizeDialog"), "Canvas size opens its dialog"
    page.click('#sizeDialog button[value="cancel"]')
