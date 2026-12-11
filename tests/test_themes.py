"""The Theme select of the Layout view opens the layout of each theme."""

from conftest import Editor


def boxes(ed: Editor) -> list[str]:
    return ed.js("() => HALVES.flatMap((half) => layout.boxes[half].map((b) => b.name))")


def test_theme_select(editor: Editor) -> None:
    ed, page = editor, editor.page
    ed.goto()
    options = ed.js("() => [...$('themeSel').options].map((o) => o.value)")
    assert options == ["eye", "gem", "skulls"] and page.input_value("#themeSel") == "eye", f"the themes, eye open: {options}"
    assert "profiles" in boxes(ed) and "profiles_skulls" not in boxes(ed), "the eye theme has the profiles widget"
    assert "eye.toml" in page.inner_text("#status"), "the status names the theme"

    # Another theme: its boxes and previews. The half stays.
    ed.js("() => setHalf('peripheral')")
    page.select_option("#themeSel", "skulls")
    page.wait_for_function("() => layout.theme === 'skulls'")
    assert "profiles_skulls" in boxes(ed) and "profiles" not in boxes(ed), "the skulls theme has the profiles_skulls widget"
    assert ed.js("() => layout.half") == "peripheral", "the half stays when the theme changes"
    assert page.title() == "skulls - 1-bit pixel editor"

    # Unsaved changes: Cancel keeps the theme and the change, OK opens the other theme.
    ed.js("() => setHalf('central')")
    page.click("#boxList div:first-child")
    page.keyboard.press("ArrowDown")
    assert ed.js("() => layoutDirty()"), "the move is not saved"
    ed.accept_confirm = False
    page.select_option("#themeSel", "eye")
    page.wait_for_timeout(200)
    assert ed.dialogs and "Discard the unsaved changes of the skulls theme?" in ed.dialogs[-1], ed.dialogs
    assert ed.js("() => layout.theme") == "skulls" and page.input_value("#themeSel") == "skulls", "Cancel keeps the theme"
    assert ed.js("() => layoutDirty()"), "Cancel keeps the change"

    # Save writes the files of the open theme.
    name, saved = ed.download(lambda: ed.js("() => saveLayout()"))
    assert name == "skulls.toml" and "profiles_skulls" in saved, "Save writes the file of the skulls theme"
    assert "themes/skulls.toml" in ed.js("() => layout.message"), ed.js("() => layout.message")

    ed.accept_confirm = True
    page.click("#boxList div:first-child")
    page.keyboard.press("ArrowDown")
    page.select_option("#themeSel", "eye")
    page.wait_for_function("() => layout.theme === 'eye'")
    assert "profiles" in boxes(ed) and not ed.js("() => layoutDirty()"), "OK discards the change and opens the eye theme"

    # The gem theme: the gauge and the squares.
    page.select_option("#themeSel", "gem")
    page.wait_for_function("() => layout.theme === 'gem'")
    assert {"wpm_gauge", "profiles_squares", "layer_upper"} <= set(boxes(ed)), "the gem theme has the gauge, the squares and layer_upper"
