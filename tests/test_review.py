"""Save layout keeps every line of assets/layout.toml, also after an undo."""

import re

from conftest import Editor


def open_with(ed: Editor, text: str) -> None:
    """Open the editor with text as assets/layout.toml."""
    ed.page.route("**/assets/layout.toml", lambda r: r.fulfill(body=text, content_type="text/plain"))
    ed.goto()


def saved(ed: Editor) -> str:
    _, text = ed.download(lambda: ed.js("() => saveLayout()"))
    return text


def add_text(ed: Editor, text: str) -> None:
    ed.start("addBox()")
    ed.page.select_option("#addKind", "text")
    ed.page.fill("#addText", text)
    ed.page.click('#addDialog button[value="ok"]')
    ed.finish()
    ed.page.wait_for_function("(t) => layout.boxes[layout.half].some((b) => b.name === t)", arg=text)


def box_lines(text: str) -> int:
    return sum(1 for line in text.split("\n") if re.match(r"^\s*\{", line))


def test_save_after_undo_keeps_all_lines(editor: Editor) -> None:
    ed = editor
    open_with(ed, (ed.site / "assets/layout.toml").read_text())
    add_text(ed, "HI")
    first = saved(ed)
    assert '{ text = "HI"' in first, "the first save has the new box"
    ed.page.keyboard.press("ControlOrMeta+z")
    assert len(ed.page.query_selector_all("#boxList div")) == 11, "undo after a save changes nothing"
    ed.js("() => setHalf('peripheral')")
    ed.page.keyboard.press("Tab")
    ed.page.click("#boxList div:nth-child(1)")
    ed.page.keyboard.press("ArrowRight")
    second = saved(ed)
    assert box_lines(second) == box_lines(first), (
        f"the second save keeps every box ({box_lines(first)} -> {box_lines(second)})"
    )
    assert re.search(r"^peripheral = \[$", second, re.M), "the peripheral header stays"


def test_empty_half_on_one_line(editor: Editor) -> None:
    # peripheral = [] on one line opens, and a new box makes it a list.
    ed = editor
    text = re.sub(r"peripheral = \[[\s\S]*?\n\]", "peripheral = []  # none yet", (ed.site / "assets/layout.toml").read_text())
    open_with(ed, text)
    assert "Cannot" not in (ed.page.text_content("#status") or ""), "the layout opens"
    ed.js("() => setHalf('peripheral')")
    assert len(ed.page.query_selector_all("#boxList div")) == 0, "peripheral has no boxes"
    add_text(ed, "HI")
    out = saved(ed)
    assert re.search(r'peripheral = \[\n  \{ text = "HI"[^\n]*\n\]  # none yet', out), (
        f"the list is written on lines:\n{out[out.index('peripheral'):]}"
    )
