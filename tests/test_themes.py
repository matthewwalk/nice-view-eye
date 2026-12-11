"""The Theme select of the Layout view opens the layout of each theme."""

from conftest import OTHER, OTHER_FILE, THEME, Editor


def boxes(ed: Editor) -> list[str]:
    return ed.js("() => HALVES.flatMap((half) => layout.boxes[half].map((b) => b.name))")


def test_theme_select(editor: Editor) -> None:
    ed, page = editor, editor.page
    ed.goto()
    options = ed.js("() => [...$('themeSel').options].map((o) => o.value)")
    assert options == sorted([THEME, OTHER]) and page.input_value("#themeSel") == THEME, f"the themes, the default open: {options}"
    first = boxes(ed)
    assert f"{THEME}.toml" in page.inner_text("#status"), "the status names the theme"

    # Another theme: its boxes and previews. The half stays.
    ed.js("() => setHalf('peripheral')")
    page.select_option("#themeSel", OTHER)
    page.wait_for_function(f"() => layout.theme === '{OTHER}'")
    assert boxes(ed) != first, "the other theme shows its own boxes"
    assert ed.js("() => layout.half") == "peripheral", "the half stays when the theme changes"
    assert page.title() == f"{OTHER} - 1-bit pixel editor"

    # Unsaved changes: Cancel keeps the theme and the change, OK opens the other theme.
    ed.js("() => setHalf('central')")
    page.click("#boxList div:first-child")
    page.keyboard.press("ArrowDown")
    assert ed.js("() => layoutDirty()"), "the move is not saved"
    ed.accept_confirm = False
    page.select_option("#themeSel", THEME)
    page.wait_for_timeout(200)
    assert ed.dialogs and f"Discard the unsaved changes of the {OTHER} theme?" in ed.dialogs[-1], ed.dialogs
    assert ed.js("() => layout.theme") == OTHER and page.input_value("#themeSel") == OTHER, "Cancel keeps the theme"
    assert ed.js("() => layoutDirty()"), "Cancel keeps the change"

    # Save writes the files of the open theme.
    other_boxes = boxes(ed)
    name, saved = ed.download(lambda: ed.js("() => saveLayout()"))
    assert name == f"{OTHER}.toml" and all(f'"{b}"' in saved for b in other_boxes), "Save writes the file of the open theme"
    assert OTHER_FILE in ed.js("() => layout.message"), ed.js("() => layout.message")

    ed.accept_confirm = True
    page.click("#boxList div:first-child")
    page.keyboard.press("ArrowDown")
    page.select_option("#themeSel", THEME)
    page.wait_for_function(f"() => layout.theme === '{THEME}'")
    assert boxes(ed) == first and not ed.js("() => layoutDirty()"), "OK discards the change and opens the default theme"
