"""Enter in a dialog clicks its OK button, Escape cancels, and OK shows on the right of Cancel."""

import pytest

from conftest import Editor

pytestmark = pytest.mark.viewport(1300, 950)


def test_ok_is_right_of_cancel(editor: Editor) -> None:
    editor.goto()
    sides = editor.js("""() => [...document.querySelectorAll("dialog")].map((d) => {
      d.showModal();
      const ok = d.querySelector('[value="ok"]').getBoundingClientRect(), cancel = d.querySelector('[value="cancel"]').getBoundingClientRect();
      d.close();
      return `${d.id}:${ok.left > cancel.left}`;
    })""")
    assert sides and all(x.endswith("true") for x in sides), f"OK shows on the right of Cancel: {sides}"


def test_enter_and_escape(editor: Editor) -> None:
    ed = editor
    ed.goto()
    page = ed.page

    # Add box: Enter in the text field adds the box.
    before = ed.js("() => curBoxes().length")
    ed.start("addBox()")
    page.select_option("#addKind", "text")
    page.fill("#addText", "HI")
    page.press("#addText", "Enter")
    ed.finish()
    assert ed.js("(n) => curBoxes().length === n + 1 && curBoxes().at(-1).name === 'HI'", before), "Enter adds the box"

    # Escape cancels.
    ed.start("addBox()")
    page.wait_for_function("() => $('addDialog').open")
    page.keyboard.press("Escape")
    ed.finish()
    assert ed.js("(n) => curBoxes().length === n + 1", before), "Escape adds no box"

    # New asset: Enter in the role field creates it.
    ed.start("newAsset()")
    page.select_option("#assetFrom", "blank")
    page.select_option("#assetKind", "icons")
    page.fill("#assetRole", "enter_icon")
    page.press("#assetRole", "Enter")
    ed.finish()
    assert ed.js("() => entryOf('enter_icon') !== null && document.body.classList.contains('pixels')"), "Enter creates the new asset"

    # New image: Enter in the width field makes the image.
    ed.start("(state.dirty = false, newImage())")
    page.fill("#sizeW", "20")
    page.fill("#sizeH", "30")
    page.press("#sizeW", "Enter")
    ed.finish()
    assert ed.js("() => [W, H].join()") == "20,30", "Enter makes the 20 x 30 image"

    # Shrink and crop: Enter in the shrink field applies it.
    ed.start("shrinkImage()")
    page.wait_for_function("() => $('shrinkDialog').open")
    page.fill("#shrinkScale", "2")
    page.press("#shrinkScale", "Enter")
    ed.finish()
    size = ed.js("() => [W, H].join()")
    assert size == "10,15", f"Enter applies the shrink: {size}"
