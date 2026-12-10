"""Type in the text field of a box, then click another box on the canvas."""

from conftest import Editor
from test_layout_view import at, layout_canvas, rows


def test_text_field_commits_to_its_own_box(editor: Editor) -> None:
    ed = editor
    ed.goto()
    page = ed.page
    c = layout_canvas(ed)

    page.mouse.click(*at(c, 5, 22))  # the BAT text
    page.click('#props input[type="text"]')
    page.keyboard.type("ttt")
    page.mouse.click(*at(c, 30, 52))  # the keyname widget
    r = rows(ed)
    assert any("BATttt" in x for x in r), f"the typed text goes to the BAT box: {r}"
    assert any(x.startswith("cur") and "keyname" in x for x in r), "keyname is selected and keeps its name"
    assert not any(x.startswith("cur bad") or ("bad" in x and "keyname" in x) for x in r), "the keyname box has no problem"
    assert page.eval_on_selector("#props select", "(s) => s.value") == "keyname", "the panel shows the keyname select"
    assert page.query_selector('#props input[type="text"]') is None, "the panel has no text field"

    # Enter commits the text while the box stays selected.
    page.mouse.click(*at(c, 5, 22))
    page.click('#props input[type="text"]')
    page.keyboard.type("Z")
    page.keyboard.press("Enter")
    assert any("BATtttZ" in x for x in rows(ed)), "Enter commits the text"

    # Undo the two edits: BAT again.
    page.mouse.click(*at(c, 30, 52))
    page.keyboard.press("ControlOrMeta+z")
    page.keyboard.press("ControlOrMeta+z")
    r = rows(ed)
    assert any("|textBAT" in x for x in r) or any(("BAT" in x and "BATt" not in x) for x in r), f"two undos give BAT again: {r}"
