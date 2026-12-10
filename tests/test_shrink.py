"""The Shrink and crop dialog: asset import, File > Open image, and Pixels."""

import re
from pathlib import Path

import pytest
from PIL import Image

from conftest import SCREEN_H, SCREEN_W, Editor, SampleArt

pytestmark = pytest.mark.viewport(1300, 950)


def file_payload(path: Path, name: str | None = None) -> dict:
    name = name or path.name
    mime = "image/gif" if name.endswith(".gif") else "image/png"
    return {"name": name, "mimeType": mime, "buffer": path.read_bytes()}


def open_editor(ed: Editor) -> None:
    ed.goto()
    # No picker: the dialogs use the file input.
    ed.js("() => { window.showOpenFilePicker = undefined; }")


def new_from_files(ed: Editor, kind: str, files: list[dict]) -> None:
    """Start New asset and pick files with the file input. ed.finish() waits for newAsset."""
    ed.start("newAsset()")
    ed.page.select_option("#assetFrom", "file")
    ed.page.select_option("#assetKind", kind)
    with ed.page.expect_file_chooser() as chooser:
        ed.page.click("#assetPick")
    chooser.value.set_files(files)
    ed.page.wait_for_function("() => $('assetFile').textContent !== 'no file'")


def ok_create(ed: Editor) -> None:
    ed.page.click('#assetDialog button[value="ok"]')


def dialog_open(ed: Editor) -> None:
    ed.page.wait_for_function("() => $('shrinkDialog').open")


def st(ed: Editor) -> dict:
    return ed.js("""() => ({
      shrink: Number($("shrinkScale").value), range: Number($("shrinkRange").value), trim: $("shrinkTrim").checked,
      text: $("shrinkSize").textContent, bad: $("shrinkSize").classList.contains("bad"), title: $("shrinkTitle").textContent,
      ok: $("shrinkOk").textContent, ms: !$("shrinkMs").classList.contains("off"), frames: !$("shrinkFrame").classList.contains("off"),
    })""")


def result(text: str) -> tuple[int, int]:
    m = re.search(r"The result is (\d+) x (\d+) px", text)
    assert m, text
    return int(m[1]), int(m[2])


def set_shrink(ed: Editor, v: float) -> None:
    ed.js("(v) => { $('shrinkRange').value = v; $('shrinkRange').dispatchEvent(new Event('input')); }", v)


def click_ok(ed: Editor) -> None:
    ed.page.click("#shrinkOk")


def canvas_box(ed: Editor) -> dict:
    return ed.page.eval_on_selector(
        "#shrinkCanvas", "(c) => { const r = c.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; }"
    )


def drag(ed: Editor, a: tuple[float, float], b: tuple[float, float], steps: int = 6, shift: bool = False) -> None:
    mouse, keyboard = ed.page.mouse, ed.page.keyboard
    if shift:
        keyboard.down("Shift")
    mouse.move(*a)
    mouse.down()
    mouse.move(*b, steps=steps)
    mouse.up()
    if shift:
        keyboard.up("Shift")


def crop_outline(ed: Editor, w: int, h: int) -> tuple[int, int, int, int]:
    """The crop box (x, y, w, h) in px of the w x h shrunk image, from its outline in the accent color."""
    return tuple(ed.js(
        """([w, h]) => {
          const c = $("shrinkCanvas"), d = c.getContext("2d").getImageData(0, 0, c.width, c.height).data;
          let x0 = c.width, y0 = c.height, x1 = -1, y1 = -1;
          for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) {
            const i = (y * c.width + x) * 4;
            if (d[i] === 0x7a && d[i + 1] === 0xa2 && d[i + 2] === 0xf7) {
              x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y);
            }
          }
          const kx = c.width / w, ky = c.height / h;
          const x = Math.round(x0 / kx), y = Math.round(y0 / ky);
          return [x, y, Math.round((x1 + 1) / kx) - x, Math.round((y1 + 1) / ky) - y];
        }""",
        [w, h],
    ))


def lit_counts(ed: Editor) -> list[int]:
    return ed.js("() => state.frames.map((f) => f.reduce((a, v) => a + v, 0))")


def test_import_gif_fit_and_edit(editor: Editor, sample_art: SampleArt) -> None:
    ed = editor
    open_editor(ed)
    uw, uh = sample_art.union_box

    # 1. The sample GIF: the shrink starts at 2 (1 px for each 2 x 2 block).
    new_from_files(ed, "art", [file_payload(sample_art.gif)])
    ok_create(ed)
    dialog_open(ed)
    s = st(ed)
    assert s["shrink"] == 2 and s["range"] == 2 and s["ok"] == "Import" and s["title"] == "Import skull_runes.gif", (
        f"the shrink starts at the pixel size 2: {s}"
    )
    assert uw > SCREEN_W or uh > SCREEN_H, "the sample art is larger than the display at its pixel size"
    assert s["trim"] and result(s["text"]) == (uw, uh) and s["bad"], (
        f"the result is {uw} x {uh} (the lit pixels of all frames), larger than the display: {s['text']}"
    )
    assert f"({sample_art.gif_frames} frames)" in s["text"], f"all frames are read: {s['text']}"
    assert s["frames"] and not s["ms"], "a GIF shows the frame slider and no Frame ms"

    # 2. Shrink more with the slider: the result gets smaller.
    set_shrink(ed, 4)
    s = st(ed)
    at4 = result(s["text"])
    assert s["shrink"] == 4 and at4[0] <= uw // 2 + 2 and at4[1] <= uh // 2 + 2, f"a shrink of 4 makes the result smaller: {at4}"

    # 3. Fit: the smallest shrink at which the result fits the display.
    ed.page.click("#shrinkFit")
    s = st(ed)
    fit = result(s["text"])
    fit_shrink = s["shrink"]
    assert fit[0] <= SCREEN_W and fit[1] <= SCREEN_H and not s["bad"], f"Fit makes the result fit the display: {fit_shrink} -> {fit}"
    set_shrink(ed, round((fit_shrink - 0.05) * 100) / 100)
    below = result(st(ed)["text"])
    assert below[0] > SCREEN_W or below[1] > SCREEN_H, f"a smaller shrink than Fit does not fit: {below}"
    set_shrink(ed, fit_shrink)

    # 4. Import, then Edit: Pixels opens the art at the shrunk size.
    click_ok(ed)
    ed.finish()
    art = ed.js("() => { const f = layout.files[`assets/${entryOf('skull_runes').path}`]; return [f.w, f.h]; }")
    assert tuple(art) == fit, f"the new file has the size of the result: {art}"
    ed.page.click('#artList .asset[data-role="skull_runes"] button:has-text("Edit")')
    ed.page.wait_for_function("() => document.body.classList.contains('pixels')")
    opened = ed.js("() => [W, H, state.frames.length, state.durations]")
    assert (opened[0], opened[1], opened[2]) == (*fit, sample_art.gif_frames), f"Edit opens the shrunk art, not the file size: {opened[:3]}"
    assert opened[3] == [90] * sample_art.gif_frames, f"each frame keeps its 90 ms: {opened[3]}"
    lit = lit_counts(ed)
    for k, n in zip(sample_art.red_frames, sample_art.red_lit):
        # Each art pixel covers (2 / shrink)^2 px of the result.
        expect = n * (2 / fit_shrink) ** 2
        assert lit[k] > 0.5 * expect, f"a frame of only red art has many lit pixels: frame {k}, {lit[k]} of about {expect:.0f}"
    ed.page.keyboard.press("l")


def test_crop_target_and_frames_from_pngs(editor: Editor, sample_art: SampleArt) -> None:
    ed = editor
    open_editor(ed)
    full_w, full_h = sample_art.gif_size[0] // 2, sample_art.gif_size[1] // 2

    # 5. Crop: a drag on the image keeps only that part, and Whole image undoes it.
    new_from_files(ed, "art", [file_payload(sample_art.gif)])
    ed.page.fill("#assetRole", "skull_crop")
    ok_create(ed)
    dialog_open(ed)
    ed.js("() => { $('shrinkTrim').checked = false; $('shrinkTrim').dispatchEvent(new Event('change')); }")
    full = result(st(ed)["text"])
    assert full == (full_w, full_h), f"without the border trim the result is {full_w} x {full_h}: {full}"
    box = canvas_box(ed)

    def px(x: float, y: float) -> tuple[float, float]:
        return box["x"] + (x / full_w) * box["w"], box["y"] + (y / full_h) * box["h"]

    drag(ed, px(10, 40), px(85, 150))
    cropped = result(st(ed)["text"])
    assert abs(cropped[0] - 75) <= 2 and abs(cropped[1] - 110) <= 2, (
        f"a drag from (10, 40) to (85, 150) crops to about 75 x 110: {cropped}"
    )
    set_shrink(ed, 4)
    cropped4 = result(st(ed)["text"])
    assert abs(cropped4[0] - 37.5) <= 2 and abs(cropped4[1] - 55) <= 2, f"the crop stays on the same part at another shrink: {cropped4}"
    ed.page.click("#shrinkWhole")
    whole4 = result(st(ed)["text"])
    assert whole4[0] >= full_w // 2 - 1 and whole4[0] > cropped4[0], f"Whole image removes the crop: {whole4}"

    # A crop that fits the target: the warning goes, and the dialog and the
    # image stay where they are under the drag.
    set_shrink(ed, 2)
    before = canvas_box(ed)
    drag(ed, px(20, 50), px(70, 120))
    small = result(st(ed)["text"])
    assert not st(ed)["bad"], f"a 50 x 70 crop fits the target: {small}"
    assert small == (50, 70), f"a drag from (20, 50) to (70, 120) crops to 50 x 70: {small}"
    assert canvas_box(ed)["y"] == before["y"], "the image does not move when the warning goes"
    ed.page.click("#shrinkWhole")

    # A drag from outside the image keeps the full width: only the top and bottom go.
    set_shrink(ed, 2)
    img = canvas_box(ed)
    stage = ed.page.eval_on_selector("#shrinkStage", "(el) => { const r = el.getBoundingClientRect(); return { x: r.left, w: r.width }; }")
    assert img["x"] - stage["x"] > 20, f"the stage has room left of the image: {img['x'] - stage['x']} px"
    drag(ed, (stage["x"] + 5, img["y"] + img["h"] * 0.3), (stage["x"] + stage["w"] - 5, img["y"] + img["h"] * 0.6))
    band = result(st(ed)["text"])
    assert band[0] == full_w and abs(band[1] - 0.3 * full_h) <= 2, (
        f"a drag from outside the left edge to outside the right edge keeps all {full_w} px of width: {band}"
    )

    # Shift+drag keeps the shape of the display, and Fit then fills the display.
    # The width of the drag sets the box.
    ed.page.click("#shrinkWhole")
    drag(ed, px(22, 54), px(75, 120), shift=True)
    shaped = result(st(ed)["text"])
    assert abs(shaped[0] - 53) <= 2, f"Shift+drag keeps the width of the drag: {shaped}"
    assert abs(shaped[1] / shaped[0] - SCREEN_H / SCREEN_W) < 0.03, f"Shift+drag gives the shape of the display: {shaped}"
    ed.page.click("#shrinkFit")
    filled = result(st(ed)["text"])
    assert SCREEN_W - 2 <= filled[0] <= SCREEN_W and SCREEN_H - 3 <= filled[1] <= SCREEN_H, (
        f"Fit makes the shaped crop fill the display: {st(ed)['shrink']} -> {filled}"
    )
    ed.page.click("#shrinkWhole")

    # A target of 68 x 126 (the peripheral art box): Fit and Shift+drag use it.
    tgt = ed.js("() => [$('shrinkTW').value, $('shrinkTH').value].join()")
    assert tgt == f"{SCREEN_W},{SCREEN_H}", f"the target starts at the display size: {tgt}"
    ed.page.fill("#shrinkTH", "126")
    s = st(ed)
    assert "larger than the 68 x 126 px target" in s["text"], f"the warning names the target: {s['text']}"
    ed.page.click("#shrinkFit")
    fit126 = result(st(ed)["text"])
    assert fit126[0] <= 68 and fit126[1] <= 126 and (fit126[0] >= 66 or fit126[1] >= 123), f"Fit fits the 68 x 126 target: {fit126}"
    set_shrink(ed, 2)
    drag(ed, px(22, 54), px(75, 120), shift=True)
    shaped126 = result(st(ed)["text"])
    assert abs(shaped126[1] / shaped126[0] - 126 / 68) < 0.03, f"Shift+drag gives the shape of the target: {shaped126}"
    ed.page.click("#shrinkWhole")
    ed.page.click('#shrinkDialog button[value="cancel"]')
    ed.finish()
    assert ed.js("() => !entryOf('skull_crop')"), "Cancel adds no role"

    # 6. Frames in single PNGs: one GIF in name order with the Frame ms.
    pngs = sample_art.pngs
    new_from_files(ed, "art", [file_payload(pngs["f3.png"]), file_payload(pngs["f1.png"]), file_payload(pngs["f2.png"])])
    assert ed.page.input_value("#assetRole") == "f", "the role name is the name without the frame number"
    ok_create(ed)
    dialog_open(ed)
    s = st(ed)
    assert s["shrink"] == 2.25 and s["ms"] and s["title"] == "Import 3 files as frames", (
        f"the dot grid starts at 2.25 with a Frame ms field: {s['shrink']} {s['title']}"
    )
    assert ed.js("() => [$('shrinkTW').value, $('shrinkTH').value].join()") == "68,126", "the next dialog keeps the 68 x 126 target"
    ed.page.fill("#shrinkTH", "160")
    ed.page.fill("#shrinkMs", "150")
    click_ok(ed)
    ed.finish()
    assert ed.js("() => entryOf('f')?.path") == "art/f.gif", "the frames become art/f.gif"
    ed.page.click('#artList .asset[data-role="f"] button:has-text("Edit")')
    ed.page.wait_for_function("() => document.body.classList.contains('pixels') && state.asset?.role === 'f'")
    assert ed.js("() => state.frames.length === 3 && state.durations.join() === '150,150,150'"), "Edit opens the 3 frames of 150 ms"
    lit = lit_counts(ed)
    assert lit[0] < lit[1] < lit[2], f"the frames are in name order (f1 has the fewest dots): {lit}"
    # At 2.25 px the cells do not all fall on the dots: the editor keeps 7
    # of 8 dots of this art.
    assert all(n >= 0.85 * m for n, m in zip(lit, sample_art.png_lit)), (
        f"almost each dot is one lit pixel: {lit} of {sample_art.png_lit}"
    )
    check_dialogs(ed)


def check_dialogs(ed: Editor) -> None:
    assert all(d.startswith("Discard") for d in ed.dialogs), f"no other dialogs {ed.dialogs}"


def test_move_crop(editor: Editor, sample_art: SampleArt) -> None:
    # 5b. A drag that starts in the crop moves it, and the crop stays in the image.
    ed = editor
    open_editor(ed)
    full_w, full_h = sample_art.gif_size[0] // 2, sample_art.gif_size[1] // 2
    new_from_files(ed, "art", [file_payload(sample_art.gif)])
    ed.page.fill("#assetRole", "skull_move")
    ok_create(ed)
    dialog_open(ed)
    ed.js("() => { $('shrinkTrim').checked = false; $('shrinkTrim').dispatchEvent(new Event('change')); }")
    box = canvas_box(ed)

    def px(x: float, y: float) -> tuple[float, float]:
        return box["x"] + (x / full_w) * box["w"], box["y"] + (y / full_h) * box["h"]

    def cursor() -> str:
        return ed.js("() => $('shrinkStage').style.cursor")

    ed.page.mouse.move(*px(45, 85))
    assert cursor() == "", "with no crop, the stage has the crop cursor"
    drag(ed, px(20, 50), px(70, 120))
    assert crop_outline(ed, full_w, full_h) == (20, 50, 50, 70), f"the crop: {crop_outline(ed, full_w, full_h)}"

    ed.page.mouse.move(*px(45, 85))
    assert cursor() == "move", "the pointer on the crop shows the move cursor"
    drag(ed, px(45, 85), px(60, 95))
    moved = crop_outline(ed, full_w, full_h)
    assert moved == (35, 60, 50, 70), f"a drag in the crop moves it 15 px right and 10 px down: {moved}"
    assert result(st(ed)["text"]) == (50, 70), "the moved crop keeps its size"

    drag(ed, px(60, 95), (box["x"] + box["w"] + 200, box["y"] + box["h"] + 200))
    corner = crop_outline(ed, full_w, full_h)
    assert corner == (full_w - 50, full_h - 70, 50, 70), f"the crop stops at the bottom right corner: {corner}"

    drag(ed, px(full_w - 40, full_h - 60), px(full_w - 10, full_h - 20), shift=True)
    shaped = result(st(ed)["text"])
    assert shaped != (50, 70), f"Shift+drag in the crop makes a new crop: {shaped}"

    ed.page.click("#shrinkWhole")
    ed.page.mouse.move(*px(45, 85))
    assert cursor() == "", "the whole image is no crop: a drag on it makes a crop"
    ed.page.click('#shrinkDialog button[value="cancel"]')
    ed.finish()
    check_dialogs(ed)


def test_zoom(editor: Editor, sample_art: SampleArt) -> None:
    # 5c. Zoom: the buttons, Cmd+wheel at the pointer, the keys, and a crop while zoomed in.
    ed = editor
    open_editor(ed)
    new_from_files(ed, "art", [file_payload(sample_art.gif)])
    ed.page.fill("#assetRole", "skull_zoom")
    ok_create(ed)
    dialog_open(ed)
    ed.js("() => { $('shrinkTrim').checked = false; $('shrinkTrim').dispatchEvent(new Event('change')); }")
    ed.page.click("#shrinkFit")
    w, h = result(st(ed)["text"])

    def scale() -> float:
        return canvas_box(ed)["w"] / w

    def note() -> str:
        return ed.page.text_content("#shrinkZoomNo") or ""

    fit = scale()
    assert note().endswith("(all)"), f"the dialog opens with the whole image: {note()}"
    ed.page.click("#shrinkZoomOut")
    assert scale() == fit, "zoom out stops at the whole image"
    ed.page.click("#shrinkZoomIn")
    assert scale() > fit and not note().endswith("(all)"), f"+ zooms in: {fit} -> {scale()}"

    # Cmd+wheel keeps the image px under the pointer in place, and the stage
    # scrolls. The image is larger than the stage first: at an edge the stage
    # cannot scroll far enough to keep the px in place.
    stage = ed.page.eval_on_selector("#shrinkStage", "(el) => { const r = el.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; }")
    while canvas_box(ed)["w"] <= stage["w"] or canvas_box(ed)["h"] <= stage["h"]:
        ed.page.click("#shrinkZoomIn")
    box = canvas_box(ed)
    pointer = (stage["x"] + stage["w"] * 0.4, stage["y"] + stage["h"] * 0.6)
    under = ((pointer[0] - box["x"]) / scale(), (pointer[1] - box["y"]) / scale())
    before = scale()
    ed.page.mouse.move(*pointer)
    ed.page.keyboard.down("Meta")
    ed.page.mouse.wheel(0, -120)
    ed.page.keyboard.up("Meta")
    ed.page.wait_for_function(f"() => $('shrinkCanvas').getBoundingClientRect().width / {w} > {before}")
    box = canvas_box(ed)
    now = ((pointer[0] - box["x"]) / scale(), (pointer[1] - box["y"]) / scale())
    assert abs(now[0] - under[0]) < 0.5 and abs(now[1] - under[1]) < 0.5, f"the px under the pointer stays: {under} -> {now}"
    assert ed.js("() => { const s = $('shrinkStage'); return s.scrollWidth > s.clientWidth || s.scrollHeight > s.clientHeight; }"), (
        "the zoomed image scrolls in the stage"
    )

    # A crop drag works on the zoomed and scrolled image.
    x0, y0 = int(under[0]), int(under[1])

    def px(x: float, y: float) -> tuple[float, float]:
        return box["x"] + x * scale(), box["y"] + y * scale()

    drag(ed, px(x0, y0), px(x0 + 6, y0 + 4))
    assert crop_outline(ed, w, h) == (x0, y0, 6, 4), f"a 6 x 4 crop at ({x0}, {y0}): {crop_outline(ed, w, h)}"

    # The zoom stays when the shrink changes, and 0 shows the whole image again.
    zoomed = scale()
    ed.page.click("#shrinkWhole")
    set_shrink(ed, st(ed)["shrink"] - 1)
    w, h = result(st(ed)["text"])
    assert scale() == zoomed, f"the zoom stays at another shrink: {zoomed} -> {scale()}"
    ed.page.keyboard.press("0")
    assert note().endswith("(all)"), f"0 shows the whole image: {note()}"
    ed.page.keyboard.press("+")
    assert not note().endswith("(all)"), f"+ zooms in: {note()}"
    ed.page.click('#shrinkDialog button[value="cancel"]')
    ed.finish()
    check_dialogs(ed)


def test_open_image_shows_the_dialog(editor: Editor, sample_art: SampleArt) -> None:
    ed = editor
    open_editor(ed)

    # 7. File > Open image: an image that is not ready for the display opens the dialog.
    with ed.page.expect_file_chooser() as chooser:
        ed.js("() => { state.dirty = false; openImage(); }")
    chooser.value.set_files([file_payload(sample_art.gif)])
    dialog_open(ed)
    s = st(ed)
    assert s["title"] == "Open skull_runes.gif" and s["ok"] == "Open" and s["shrink"] == 2, f"Open image shows the dialog: {s['title']}"
    set_shrink(ed, 3)
    open3 = result(st(ed)["text"])
    click_ok(ed)
    ed.page.wait_for_function("() => state.fileName === 'skull_runes.gif'")
    assert tuple(ed.js("() => [W, H]")) == open3 and ed.js("() => state.fileHandle === null"), (
        f"the image opens at the result size, with no handle to the original: {open3}"
    )
    check_dialogs(ed)


def test_red_art_is_lit(editor: Editor, sample_art: SampleArt) -> None:
    ed = editor
    open_editor(ed)
    # At the pixel size, each art pixel is one display pixel: each red pixel
    # of the file must be lit.
    with ed.page.expect_file_chooser() as chooser:
        ed.js("() => { state.dirty = false; openImage(); }")
    chooser.value.set_files([file_payload(sample_art.gif)])
    dialog_open(ed)
    assert st(ed)["shrink"] == 2
    click_ok(ed)
    ed.page.wait_for_function("() => state.fileName === 'skull_runes.gif'")
    assert tuple(ed.js("() => [W, H]")) == sample_art.union_box
    lit = lit_counts(ed)
    assert len(lit) == sample_art.gif_frames, f"all frames survive: {len(lit)}"
    red = [lit[k] for k in sample_art.red_frames]
    assert red == sample_art.red_lit, f"each red art pixel is lit: {red}, expected {sample_art.red_lit}"
    assert all(lit[k] > 0 for k in sample_art.white_frames), f"the white frames are lit: {lit}"
    check_dialogs(ed)


def test_ready_art_opens_and_pixels_shrink_and_crop(editor: Editor) -> None:
    ed = editor
    open_editor(ed)
    with Image.open(ed.site / "assets/art/eye.gif") as eye:
        ew, eh, en = eye.width, eye.height, eye.n_frames

    # 8. An image that is ready for the display opens with no dialog.
    with ed.page.expect_file_chooser() as chooser:
        ed.js("() => { state.dirty = false; openImage(); }")
    chooser.value.set_files([file_payload(ed.site / "assets/art/eye.gif")])
    ed.page.wait_for_function("() => state.fileName === 'eye.gif'")
    assert ed.js(f"() => !$('shrinkDialog').open && W === {ew} && H === {eh} && state.frames.length === {en}"), (
        f"the eye art opens at once at {ew} x {eh}"
    )

    # 9. Pixels: Shrink and crop on the open image, and undo.
    ed.start("shrinkImage()")
    dialog_open(ed)
    s = st(ed)
    assert s["shrink"] == 1 and s["ok"] == "Apply" and not s["trim"], f"Shrink and crop starts at 1 for art at 1 px: {s}"
    set_shrink(ed, 2)
    click_ok(ed)
    ed.finish()
    size = ed.js("() => [W, H]")
    assert size[0] == ew // 2 and size[1] in (eh // 2, eh // 2 - 1), f"a shrink of 2 makes the eye about {ew // 2} x {eh // 2}: {size}"
    ed.page.keyboard.press("Meta+z")
    assert ed.js("() => [W, H, state.frames.length]") == [ew, eh, en], f"undo gives the {ew} x {eh} frames back"

    # 10. Pixels: Crop to selection, and undo.
    ed.js("() => { setTool('select'); state.sel = { x: 10, y: 20, w: 30, h: 40 }; renderAll(); }")
    ed.page.click('.menu:has([data-act="cropToSel"]) > button')
    ed.page.click('.menu.open [data-act="cropToSel"]')
    assert ed.js("() => [W, H, state.frames.length, state.sel]") == [30, 40, en, None], "Crop to selection crops every frame to 30 x 40"
    ed.page.keyboard.press("Meta+z")
    assert ed.js("() => [W, H]") == [ew, eh], "undo gives the whole frames back"
    check_dialogs(ed)
