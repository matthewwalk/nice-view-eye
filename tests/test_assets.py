"""The asset list of the Layout view: widget images, art files, new art and Save layout."""

import json
from pathlib import Path

import pytest
from PIL import Image

from conftest import ART, ART_DIR, ART_SIZE, DOT, FONT, THEME, THEME_FILE, WIDGETS, Editor

AW, AH = ART_SIZE
STEM = Path(ART).stem


@pytest.fixture
def ed(editor: Editor) -> Editor:
    editor.page.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=editor.url)
    editor.goto()
    return editor


def asset_rows(ed: Editor) -> list[list]:
    return ed.page.eval_on_selector_all(
        "#artList .asset",
        """(rs) => rs.map((r) => [r.querySelector(".name").textContent, r.querySelector(".size").textContent,
          r.querySelector(".file .path").textContent, !!r.querySelector(".file .new")])""",
    )


def row_of(ed: Editor, name: str) -> list | None:
    return next((r for r in asset_rows(ed) if r[0] == name), None)


def art_box(ed: Editor) -> list | None:
    return ed.js("() => { const b = layout.boxes.peripheral.find(isArt); return b ? [b.file, b.x, b.y, b.w, b.h] : null; }")


def stub_pick(ed: Editor, url: str, name: str) -> None:
    """The next showOpenFilePicker gives the file at url, with the name name."""
    ed.js(
        """([url, name]) => {
          window.showOpenFilePicker = async () => {
            const b = await (await fetch(url)).blob();
            return [{ getFile: async () => new File([b], name, { type: b.type }) }];
          };
        }""",
        [url, name],
    )


def test_box_lists_its_images(ed: Editor) -> None:
    page = ed.page

    # The profiles box lists the images of its widget folder.
    page.click('#boxList div:has-text("profiles")')
    prof = asset_rows(ed)
    expect = []
    for f in sorted((ed.site / WIDGETS / "profiles/assets").glob("*.png")):
        with Image.open(f) as im:
            expect.append([f"profiles/{f.name}", f"{im.width}x{im.height}", f"{WIDGETS}/profiles/assets/{f.name}", False])
    assert prof == expect, f"profiles assets: {json.dumps(prof)}"
    buttons = page.eval_on_selector_all("#artList button", "(bs) => bs.map((b) => b.textContent).join()")
    assert buttons == ",".join(["Edit"] * len(expect)), "a widget image has no Choose button: the C file draws it"

    # With no box: the art files, then the images of all widgets, and New art.
    page.keyboard.press("Escape")
    names = [r[0] for r in asset_rows(ed)]
    art = [n for n in names if n.startswith("art/")]
    assert art == [f"art/{ART}"] and names[: len(art)] == art, f"the art files come first: {names}"
    icons = sorted(f"{f.parent.parent.name}/{f.name}" for f in (ed.site / WIDGETS).glob("*/assets/*.png"))
    assert sorted(names[len(art):]) == icons, f"the images of all widgets, also of widgets that the theme does not use: {names}"
    assert page.is_visible('#artList [data-act="newArt"]'), "New art is in the list"


def test_add_art_box(ed: Editor) -> None:
    # Add box: the art widget takes a file, and the box the size of the file.
    page = ed.page
    ed.js("() => { setHalf('peripheral'); layoutPush(); curBoxes().splice(curBoxes().findIndex(isArt), 1); renderLayout(); }")
    ed.start("addBox()")
    page.select_option("#addKind", "widget")
    page.select_option("#addName", "battery")
    assert page.is_hidden("#addFile"), "the File row is for the art widget only"
    page.select_option("#addName", "art")
    assert page.is_visible("#addFile"), "the art widget shows the File row"
    page.select_option("#addFile", ART)
    page.click('#addDialog button[value="ok"]')
    ed.finish()
    assert art_box(ed) == [ART, 0, 34, AW, AH], f"the art box at the first free place: {art_box(ed)}"
    assert f"art {ART}" in (page.text_content("#boxList .cur") or ""), "the box list shows the file"

    # The file select of the box shows another file, and the box takes its size.
    icon = f"{WIDGETS}/battery/assets/charging.png"
    iw, ih = ed.js("(icon) => { const f = layout.files[icon]; layout.files[artPath('still.png')] = { ...f }; renderLayout(); return [f.w, f.h]; }", icon)
    page.select_option("#props select", "still.png")
    assert art_box(ed) == ["still.png", 0, 34, iw, ih] and ed.js("() => problems(curBoxes()).size") == 0, art_box(ed)
    page.select_option("#props select", ART)
    assert art_box(ed)[0] == ART and ed.js("() => problems(curBoxes()).size") == 0
    assert f'{{ widget = "art", file = "{ART}", x = 0, y = 34, w = {AW}, h = {AH} }},' in ed.js("() => layoutText()"), "the line of the box"


def test_default_font(ed: Editor) -> None:
    # 2b. The default font is a font of a text box.
    page = ed.page
    page.click('#boxList div:has-text("BAT")')
    font_opts = page.eval_on_selector_all(
        "#props select", "(ss, f) => ss.map((s) => [...s.options].map((o) => o.value)).find((o) => o.includes(f))", FONT
    )
    assert font_opts and "default" in font_opts, f"the font select offers default: {font_opts}"
    add_fonts = ed.js("() => { $('addKind').value = 'text'; fillAddNames(); return [...$('addFont').options].map((o) => o.value); }")
    assert "default" in add_fonts, f"Add box offers the default font: {add_fonts}"
    ed.js("() => { layoutPush(); selBox().font = 'default'; renderLayout(); }")
    assert ed.js(
        "() => problems(curBoxes()).size === 0 && textBits(layout.fonts.default, 'BAT', 25, 16, 'left').bits !== undefined"
    ), "BAT in the default font fits its box and draws"
    page.keyboard.press("Escape")
    page.keyboard.press("ControlOrMeta+z")
    assert ed.js("() => curBoxes().find((b) => b.name === 'BAT').font") == FONT, "undo gives the BAT box its font again"


def test_widget_box_added_again(ed: Editor) -> None:
    # 2c. A widget box added again gets the size of the layout and shows the preview, not a hatch.
    page = ed.page
    region = """() => {
      const b = curBoxes().find((x) => x.name === "wpm_chart"), s = layout.scale;
      return [b.w, b.h, [...lctx.getImageData(b.x * s, b.y * s, b.w * s, b.h * s).data].join()];
    }"""
    w0, h0, chart_before = ed.js(region)
    ed.js("() => { layoutPush(); curBoxes().splice(curBoxes().findIndex((b) => b.name === 'wpm_chart'), 1); layout.sel = null; renderLayout(); }")
    ed.start("addBox()")
    page.select_option("#addKind", "widget")
    page.select_option("#addName", "wpm_chart")
    page.click('#addDialog button[value="ok"]')
    ed.finish()
    ed.js("() => { const b = curBoxes().find((x) => x.name === 'wpm_chart'); b.y = 66; layout.sel = null; renderLayout(); }")
    cw, ch, chart_after = ed.js(region)
    assert (cw, ch) == (w0, h0) == (68, 35), f"wpm_chart comes back at 68 x 35: {cw} x {ch}"
    assert chart_after == chart_before, "wpm_chart shows its preview again"
    page.keyboard.press("ControlOrMeta+z")
    page.keyboard.press("ControlOrMeta+z")
    assert ed.js("() => layoutText() === layout.text"), "two undos give the layout of the file"


def test_art_files_new_art_and_save(ed: Editor) -> None:
    page, kb = ed.page, ed.page.keyboard
    theme = (ed.site / THEME_FILE).read_text()

    # 1. Choose another file for the art box: the box takes its size. A file that is not an image is refused.
    kb.press("p")
    page.click(f'#boxList div:has-text("{ART}")')
    stub_pick(ed, f"/{THEME_FILE}", "notes.png")
    page.click('#artList button:has-text("Choose...")')
    page.wait_for_timeout(300)
    assert len(ed.dialogs) == 1 and "Cannot read" in ed.dialogs[0] and art_box(ed)[0] == ART, (
        f"a file that is not an image is refused: {ed.dialogs}"
    )
    stub_pick(ed, f"/{DOT}", "Open Eye.png")
    page.click('#artList button:has-text("Choose...")')
    page.click("#shrinkOk")
    page.wait_for_function("() => layout.boxes.peripheral.some((b) => b.file === 'open_eye.png')")
    assert art_box(ed)[3:] == [9, 9], f"the box takes the size of the new file: {art_box(ed)}"
    assert asset_rows(ed) == [["art/open_eye.png", "9x9", f"{ART_DIR}/open_eye.png", True]], (
        f"a file from another folder goes into the art folder with a C name, marked new: {asset_rows(ed)}"
    )
    kb.press("ControlOrMeta+z")
    assert art_box(ed) == [ART, 0, 34, AW, AH], "undo puts the file and the size back"

    # 2. The same file as in the repo is not copied again.
    stub_pick(ed, f"/{ART_DIR}/{ART}", ART)
    page.click('#artList button:has-text("Choose...")')
    page.click("#shrinkOk")
    page.wait_for_timeout(300)
    assert ed.js("() => newFiles().map(([p]) => p.split('/').at(-1)).join()") == "open_eye.png", f"{ART} is not a new file"
    assert ed.js("() => layoutText()") == theme, f"the box shows {ART} as before"

    # 3. Save writes the theme file and the new file.
    files = ed.downloads(2, lambda: ed.js("() => { saveLayout(); }"))
    assert sorted(files) == sorted([f"{THEME}.toml", "open_eye.png"]), list(files)
    assert files[f"{THEME}.toml"] == theme, "the theme file has no change"

    # 4. New art: a blank image opens in Pixels.
    ed.start("newArt()")
    page.select_option("#artFrom", "blank")
    page.fill("#artName", "test_art")
    page.fill("#artW", "8")
    page.fill("#artH", "6")
    page.click('#artDialog button[value="ok"]')
    ed.finish()
    page.wait_for_function("() => document.body.classList.contains('pixels')")
    assert ed.js("() => [W, H, state.asset?.path, state.dirty].join()") == f"8,6,{ART_DIR}/test_art.png,true", "the blank 8 x 6 art opens in Pixels"
    kb.press("l")
    kb.press("Escape")
    assert row_of(ed, "art/test_art.png")[1:] == ["8x6", f"{ART_DIR}/test_art.png", True], "the new art is in the list, marked new"

    # 4b. Edit opens the new art before the layout is saved.
    ed.dialogs.clear()
    page.click('#artList .asset:has-text("test_art") button:has-text("Edit")')
    page.wait_for_function("() => document.body.classList.contains('pixels')")
    assert not any("Cannot open" in d for d in ed.dialogs) and ed.js("() => [W, H].join()") == "8,6", (
        f"Edit opens the unsaved new art: {' | '.join(ed.dialogs)}"
    )
    kb.press("l")
    kb.press("Escape")

    # 4c. A name that other art has is refused.
    ed.dialogs.clear()
    ed.start("newArt()")
    page.select_option("#artFrom", "blank")
    page.fill("#artName", STEM)
    page.click('#artDialog button[value="ok"]')
    ed.finish()
    assert ed.dialogs and f"{STEM} is the name of other art" in ed.dialogs[-1], ed.dialogs

    # 5. New art from a file in another folder (the file input, with no picker).
    ed.js("() => { window.showOpenFilePicker = undefined; }")
    ed.start("newArt()")
    page.select_option("#artFrom", "file")
    with page.expect_file_chooser() as chooser:
        page.click("#artPick")
    eye = (ed.site / ART_DIR / ART).read_bytes()
    chooser.value.set_files([{"name": "My Eye.gif", "mimeType": "image/gif", "buffer": eye}])
    page.wait_for_function("() => $('artFile').textContent === 'My Eye.gif'")
    assert page.input_value("#artName") == "my_eye", "the name comes from the file name"
    page.click('#artDialog button[value="ok"]')
    page.click("#shrinkOk")
    ed.finish()
    assert row_of(ed, "art/my_eye.gif") == ["art/my_eye.gif", f"{AW}x{AH}", f"{ART_DIR}/my_eye.gif", True], (
        "the GIF is new art at its own size"
    )
    assert "my_eye.gif" in ed.js("() => { fillAddNames(); return [...$('addFile').options].map((o) => o.value); }"), "Add box offers the new art"

    files2 = ed.downloads(3, lambda: ed.js("() => { saveLayout(); }"))
    assert sorted(files2) == sorted([f"{THEME}.toml", "my_eye.gif", "test_art.png"]), f"Save downloads the new files: {list(files2)}"
    assert not any(new for *_, new in asset_rows(ed)) and ed.js("() => !layoutDirty()"), "after the save no file is marked new"

    # 6. A new size for an art box changes the art canvas in Pixels.
    page.click(f'#boxList div:has-text("{ART}")')
    page.fill("#props .xywh input >> nth=3", "120")
    kb.press("Enter")
    page.wait_for_function("() => document.body.classList.contains('pixels')")
    assert ed.js("() => [W, H, state.asset?.path, state.dirty, state.frames.length > 1].join()") == f"{AW},120,{ART_DIR}/{ART},true,true", (
        f"the art opens at {AW} x 120 with its frames"
    )

    # 7. More than one frame saves as a GIF.
    ed.js("() => { window.showSaveFilePicker = undefined; }")
    gif = ed.downloads(1, lambda: ed.js("() => { save(true); }"))
    assert list(gif) == [ART], f"Save as downloads a GIF: {list(gif)}"


def test_save_frames_and_png(ed: Editor) -> None:
    # 9. Two frames named .png download as .gif, and one frame stays a PNG.
    ed.js("() => { window.showSaveFilePicker = undefined; }")
    ed.start("newImage()")
    ed.page.click('#sizeDialog button[value="ok"]')
    ed.finish()
    ed.page.wait_for_function("() => state.fileName === 'untitled.png' && state.frames.length === 1")
    ed.js("() => { state.fileName = 'two.png'; addFrame(true); }")
    two = ed.downloads(1, lambda: ed.js("() => { save(false); }"))
    assert list(two) == ["two.gif"], f"two frames named .png download as .gif: {list(two)}"
    ed.dialogs.clear()
    ed.js("""() => { window.showSaveFilePicker = async () => ({ name: "two.png", createWritable: async () => { throw new Error("wrote a PNG"); } });
      state.fileHandle = null; save(true); }""")
    ed.page.wait_for_timeout(200)
    assert len(ed.dialogs) == 1 and "a PNG is one frame" in ed.dialogs[0], f"a .png name from the picker is refused: {ed.dialogs}"
    ed.js("() => { while (state.frames.length > 1) deleteFrame(); window.showSaveFilePicker = undefined; }")
    one = ed.downloads(1, lambda: ed.js("() => { save(false); }"))
    assert list(one) == ["two.png"], f"one frame stays a PNG: {list(one)}"


def test_copy_cut_paste(ed: Editor) -> None:
    # 10. Copy, cut and paste in Pixels.
    page = ed.page
    ed.start("newImage()")
    page.fill("#sizeW", "8")
    page.fill("#sizeH", "8")
    page.click('#sizeDialog button[value="ok"]')
    ed.finish()

    def fire(kind: str) -> None:
        ed.js("(t) => document.dispatchEvent(new ClipboardEvent(t, { bubbles: true, cancelable: true }))", kind)

    ed.js("() => { state.frames[0][1 * W + 1] = 1; state.sel = { x: 0, y: 0, w: 3, h: 3 }; renderAll(); }")
    fire("copy")
    assert ed.js("() => clip && clip.w === 3 && clip.h === 3 && clip.bits[4] === 1 && state.frames[0][9] === 1"), (
        "copy keeps the selection and the frame"
    )
    fire("cut")
    assert ed.js("() => state.frames[0][9] === 0 && state.sel === null"), "cut clears the selection in the frame"
    fire("paste")
    assert ed.js("() => state.sel?.float?.[4] === 1 && state.sel.x === 0 && state.sel.w === 3"), "paste makes a selection of the copied pixels"
    page.keyboard.press("ControlOrMeta+z")
    ed.js("() => { state.sel = null; renderAll(); }")
    page.click('.menu:has([data-act="paste"]) > button')
    page.click('.menu.open [data-act="paste"]')
    page.wait_for_function("() => state.sel?.w === 3")
    assert ed.js("() => state.sel.float[4] === 1"), "Edit > Paste pastes the copied pixels"
    ed.dialogs.clear()
    ed.js("() => { state.sel = null; pasteClip({ x: 0, y: 0, w: 12, h: 10, bits: new Uint8Array(120).fill(1) }); }")
    assert any("Make the canvas larger" in d for d in ed.dialogs) and ed.js("() => [W, H, state.sel.w, state.sel.h].join()") == "12,10,12,10", (
        "a larger image makes the canvas larger"
    )
