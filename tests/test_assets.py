"""The asset list of the Layout view: roles, files, new assets and Save layout.

The manifest gets one more art role, `extra_art`, that no box uses.
"""

import json

import pytest

from conftest import Editor


@pytest.fixture
def manifest(editor: Editor) -> str:
    return (editor.site / "assets/assets.toml").read_text() + 'extra_art = "art/eye.gif"\n'


@pytest.fixture
def ed(editor: Editor, manifest: str) -> Editor:
    editor.page.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=editor.url)
    editor.page.route("**/assets/assets.toml", lambda r: r.fulfill(body=manifest, content_type="text/plain"))
    editor.goto()
    return editor


def asset_rows(ed: Editor) -> list[list]:
    return ed.page.eval_on_selector_all(
        "#artList .asset",
        """(rs) => rs.map((r) => [r.querySelector(".role").value ?? r.querySelector(".role").textContent,
          r.querySelector(".size").textContent, r.querySelector(".file .path").textContent, !!r.querySelector(".file .new")])""",
    )


def row_of(ed: Editor, role: str) -> list | None:
    return next((r for r in asset_rows(ed) if r[0] == role), None)


def box(ed: Editor, name: str) -> list[int] | None:
    return ed.js(
        "(n) => { const b = [...layout.boxes.central, ...layout.boxes.peripheral].find((x) => x.name === n); return b ? [b.x, b.y, b.w, b.h] : null; }",
        name,
    )


def asset_sel(role: str) -> str:
    return f'#artList .asset[data-role="{role}"]'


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


def test_profiles_box_and_new_role(ed: Editor) -> None:
    page = ed.page

    # 1. The profiles box lists its roles, with the full file names.
    page.click('#boxList div:has-text("profiles")')
    prof = asset_rows(ed)
    assert prof == [
        ["profile_icon_active", "9x9", "assets/icons/eye_open.png", False],
        ["profile_icon_inactive", "9x9", "assets/icons/eye_closed.png", False],
    ], f"profiles assets: {json.dumps(prof)}"
    assert len(page.query_selector_all("#artList .asset input.role")) == 0, "a role that C names cannot be renamed"
    buttons = page.eval_on_selector_all("#artList .asset button", "(bs) => bs.map((b) => b.textContent).join()")
    assert buttons == "Edit,Choose...,Edit,Choose...", "a role that C names has no Remove button"

    # 2. A role added to assets.toml shows with no make assets.
    page.keyboard.press("Escape")
    rows = asset_rows(ed)
    assert any(r == "extra_art" and size != "no file" for r, size, _, _ in rows), (
        f"the new art role is in the asset list: {', '.join(r[0] for r in rows)}"
    )
    names = ed.js("() => { $('addKind').value = 'image'; fillAddNames(); return [...$('addName').options].map((o) => o.value); }")
    assert "extra_art" in names, f"Add box offers the new art: {names}"


def test_default_font(ed: Editor) -> None:
    # 2b. The default font is a font of a text box.
    page = ed.page
    page.click('#boxList div:has-text("BAT")')
    font_opts = page.eval_on_selector_all(
        "#props select", "(ss) => ss.map((s) => [...s.options].map((o) => o.value)).find((o) => o.includes('alkhemikal'))"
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
    assert ed.js("() => curBoxes().find((b) => b.name === 'BAT').font") == "alkhemikal", "undo gives the BAT box its font again"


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
    ed.js("() => { const b = curBoxes().find((x) => x.name === 'wpm_chart'); b.y = 64; layout.sel = null; renderLayout(); }")
    cw, ch, chart_after = ed.js(region)
    assert (cw, ch) == (w0, h0) == (68, 35), f"wpm_chart comes back at 68 x 35: {cw} x {ch}"
    assert chart_after == chart_before, "wpm_chart shows its preview again"
    page.keyboard.press("ControlOrMeta+z")
    page.keyboard.press("ControlOrMeta+z")
    assert ed.js("() => layoutText() === layout.text"), "two undos give the layout of the file"


def test_new_widget_shows_its_preview(ed: Editor) -> None:
    # 2d. A widget that no box of the layout has shows its part of docs/widgets.png when you add it.
    page = ed.page
    assert not ed.js("() => HALVES.some((h) => layout.boxes[h].some((b) => b.name === 'profiles_skulls'))"), (
        "the layout has no profiles_skulls box"
    )
    ed.js("() => { layoutPush(); curBoxes().splice(0); layout.sel = null; renderLayout(); }")
    ed.start("addBox()")
    page.select_option("#addKind", "widget")
    page.select_option("#addName", "profiles_skulls")
    page.click('#addDialog button[value="ok"]')
    ed.finish()
    ed.js("() => { layout.sel = null; renderLayout(); }")
    w, h, lit, diff = ed.js("""() => {
      const b = curBoxes().find((x) => x.name === "profiles_skulls"), s = layout.scale;
      const shot = layout.index.widgets.profiles_skulls.shot, pv = layout.previews.widgets, p = pv.scale;
      const c = document.createElement("canvas");
      c.width = pv.img.width;
      c.height = pv.img.height;
      const ctx = c.getContext("2d");
      ctx.drawImage(pv.img, 0, 0);
      const want = ctx.getImageData(0, 0, c.width, c.height).data;
      const got = lctx.getImageData(0, 0, lctx.canvas.width, lctx.canvas.height).data;
      let lit = 0, diff = 0;
      for (let y = 0; y < b.h; y++) for (let x = 0; x < b.w; x++) {
        const i = (((shot.y + y) * p + (p >> 1)) * c.width + (shot.x + x) * p + (p >> 1)) * 4;
        const j = ((Math.floor((b.y + y + 0.5) * s)) * lctx.canvas.width + Math.floor((b.x + x + 0.5) * s)) * 4;
        if (want[i] > 128) lit++;
        if ((want[i] > 128) !== (got[j] > 128)) diff++;
      }
      return [b.w, b.h, lit, diff];
    }""")
    assert (w, h) == (43, 32), f"profiles_skulls gets its smallest box: {w} x {h}"
    assert lit > 100, f"docs/widgets.png has the skulls: {lit} lit px"
    assert diff == 0, f"the box shows its part of docs/widgets.png, not a hatch: {diff} px differ"


def test_roles_files_new_assets_and_save(ed: Editor, manifest: str) -> None:
    page, kb = ed.page, ed.page.keyboard

    # 3. Rename an art role: its image boxes follow. Undo puts it back.
    kb.press("p")
    kb.press("Escape")
    page.fill(f"{asset_sel('peripheral_art')} input.role", "eye_art")
    kb.press("Enter")
    assert box(ed, "eye_art") is not None and box(ed, "peripheral_art") is None, "the image box takes the new role name"
    kb.press("ControlOrMeta+z")
    assert box(ed, "peripheral_art") is not None, "undo puts the old role name back"
    kb.press("ControlOrMeta+Shift+z")
    assert box(ed, "eye_art") is not None, "redo renames it again"

    # 4. A bad name and a taken name are refused.
    ed.dialogs.clear()
    page.fill(f"{asset_sel('eye_art')} input.role", "Bad-Name")
    kb.press("Enter")
    page.fill(f"{asset_sel('eye_art')} input.role", "extra_art")
    kb.press("Enter")
    assert len(ed.dialogs) == 2 and box(ed, "eye_art") is not None, f"bad and taken names are refused: {' | '.join(ed.dialogs)}"

    # 4b. Remove a role that no widget names. Undo puts it back.
    page.click(f'{asset_sel("extra_art")} button:has-text("Remove")')
    assert row_of(ed, "extra_art") is None, "Remove takes the role out of the list"
    assert ed.js("() => !manifestText().includes('extra_art')"), "Remove takes the line out of assets.toml"
    kb.press("ControlOrMeta+z")
    assert row_of(ed, "extra_art") is not None, "undo puts the removed role back"

    # 5. Choose another file for the role: the box takes its size. A file that is not an image is refused.
    ed.dialogs.clear()
    stub_pick(ed, "/assets/layout.toml", "notes.png")
    page.click(f'{asset_sel("eye_art")} button:has-text("Choose...")')
    page.wait_for_timeout(300)
    assert len(ed.dialogs) == 1 and "Cannot read" in ed.dialogs[0] and row_of(ed, "eye_art")[2] == "assets/art/eye.gif", (
        f"a file that is not an image is refused: {ed.dialogs}"
    )
    stub_pick(ed, "/assets/icons/eye_open.png", "eye_open.png")
    page.click(f'{asset_sel("eye_art")} button:has-text("Choose...")')
    page.click("#shrinkOk")
    page.wait_for_function("() => layout.boxes.peripheral.some((b) => b.name === 'eye_art' && b.w === 9)")
    chosen = row_of(ed, "eye_art")
    assert chosen == ["eye_art", "9x9", "assets/art/eye_open.png", True], f"a file from another folder goes into assets/art/, marked new: {chosen}"
    assert box(ed, "eye_art")[2:] == [9, 9], f"the box takes the size of the new file: {box(ed, 'eye_art')}"
    kb.press("ControlOrMeta+z")
    assert box(ed, "eye_art")[2:] == [68, 126], "undo puts the file and the size back"
    stub_pick(ed, "/assets/art/eye.gif", "eye.gif")
    page.click(f'{asset_sel("eye_art")} button:has-text("Choose...")')
    page.click("#shrinkOk")
    page.wait_for_timeout(300)
    assert ed.js("() => newFiles().length === 0 && manifestText() === layout.manifest.text.replace('peripheral_art =', 'eye_art =')"), (
        "the same file as in the repo is not copied again"
    )

    # 6. Save writes layout.toml and assets.toml, each with its changed lines only.
    files = ed.downloads(2, lambda: ed.js("() => { saveLayout(); }"))
    assert '{ image = "eye_art", x = 0, y = 34, w = 68, h = 126 }' in files["layout.toml"], "layout.toml has the renamed image box"
    assert 'eye_art = "art/eye.gif"' in files["assets.toml"] and "peripheral_art =" not in files["assets.toml"], (
        "assets.toml has the renamed role"
    )
    before, after = manifest.split("\n"), files["assets.toml"].split("\n")
    assert len(before) == len(after) and sum(a != b for a, b in zip(before, after)) == 1, "assets.toml changes one line and keeps the comments"

    # 7. New asset: an icon role with a blank image opens in Pixels.
    ed.start("newAsset()")
    page.select_option("#assetFrom", "blank")
    page.select_option("#assetKind", "icons")
    page.fill("#assetRole", "test_icon")
    page.fill("#assetW", "8")
    page.fill("#assetH", "6")
    page.click('#assetDialog button[value="ok"]')
    ed.finish()
    page.wait_for_function("() => document.body.classList.contains('pixels')")
    assert ed.js("() => [W, H, state.asset?.role, state.dirty].join()") == "8,6,test_icon,true", "the blank 8 x 6 icon opens in Pixels"
    kb.press("l")
    kb.press("Escape")
    assert any(r == "test_icon" and size == "8x6" and new for r, size, _, new in asset_rows(ed)), "the new icon is in the asset list, marked new"

    # 7b. Edit opens the new asset before the layout is saved.
    ed.dialogs.clear()
    page.click(f'{asset_sel("test_icon")} button:has-text("Edit")')
    page.wait_for_function("() => document.body.classList.contains('pixels')")
    assert not any("Cannot open" in d for d in ed.dialogs) and ed.js("() => [W, H, state.asset?.role].join()") == "8,6,test_icon", (
        f"Edit opens the unsaved new asset: {' | '.join(ed.dialogs)}"
    )
    kb.press("l")
    kb.press("Escape")

    # 7c. New asset from a file in another folder (the file input, with no picker).
    ed.js("() => { window.showOpenFilePicker = undefined; }")
    ed.start("newAsset()")
    page.select_option("#assetFrom", "file")
    page.select_option("#assetKind", "art")
    with page.expect_file_chooser() as chooser:
        page.click("#assetPick")
    eye = (ed.site / "assets/art/eye.gif").read_bytes()
    chooser.value.set_files([{"name": "My Eye.gif", "mimeType": "image/gif", "buffer": eye}])
    page.wait_for_function("() => $('assetFile').textContent === 'My Eye.gif'")
    assert page.input_value("#assetRole") == "my_eye", "the role name comes from the file name"
    page.click('#assetDialog button[value="ok"]')
    page.click("#shrinkOk")
    ed.finish()
    assert any(
        r == "my_eye" and size == "68x126" and path == "assets/art/My_Eye.gif" and new for r, size, path, new in asset_rows(ed)
    ), "the GIF is a new art role at its own size, with no frames copied by hand"
    assert "my_eye" in ed.js("() => artRoles()"), "Add box offers the new art role"

    files2 = ed.downloads(4, lambda: ed.js("() => { saveLayout(); }"))
    lines = files2["assets.toml"].split("\n")
    last = next(i for i, line in enumerate(lines) if line.startswith("profile_indicator"))
    assert lines.index('test_icon = "icons/test_icon.png"') == last + 1, "the new role goes at the end of [icons]"
    assert 'my_eye = "art/My_Eye.gif"' in lines, "the new art role is in [art]"
    assert "test_icon.png" in files2 and "My_Eye.gif" in files2, f"Save downloads the new files: {list(files2)}"
    assert not any(new for *_, new in asset_rows(ed)) and ed.js("() => !layoutDirty()"), "after the save no file is marked new"

    # 8. A new size for an image box changes the art canvas in Pixels.
    page.click('#boxList div:has-text("eye_art")')
    page.fill("#props .xywh input >> nth=3", "120")
    kb.press("Enter")
    page.wait_for_function("() => document.body.classList.contains('pixels')")
    assert ed.js("() => [W, H, state.asset?.role, state.dirty, state.frames.length > 1].join()") == "68,120,eye_art,true,true", (
        "the art opens at 68 x 120 with its frames"
    )

    # 9. More than one frame saves as a GIF.
    ed.js("() => { window.showSaveFilePicker = undefined; }")
    gif = ed.downloads(1, lambda: ed.js("() => { save(true); }"))
    assert list(gif) == ["eye.gif"], f"Save as downloads a GIF: {list(gif)}"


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
