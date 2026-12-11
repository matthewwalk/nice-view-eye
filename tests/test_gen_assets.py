"""tools/gen_assets.py, run by uv in a copy of the repo.

The no-diff test uses the worktree as it is. The other tests use a copy of
the fixture repo (see conftest.py): its themes, art and font are fixed for
the tests, so the themes and the art of the repo do not change them. Each
case changes the test theme, unless it names another file.
"""

import filecmp
import importlib.util
import json
import re
import shutil
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from PIL import Image

from conftest import ART, ART_SIZE, FONT, FONT_NAME, KCONFIG, OTHER, OTHER_FILE, REPO, THEME, THEME_FILE, generate

SHIELD = Path("boards/shields/nice_view_themes")
GENERATED = SHIELD / "generated"
WIDGETS = SHIELD / "widgets"
LAYOUT = Path(THEME_FILE)
N = r"\d+"  # a size that comes from an icon of the repo


def last_line(proc) -> str:
    lines = (proc.stdout + proc.stderr).strip().splitlines()
    return lines[-1] if lines else ""


def diff_files(a: Path, b: Path) -> list[str]:
    """The files that are not the same in folders a and b, recursively."""
    out = []
    cmp = filecmp.dircmp(a, b)
    out += [f"only in one: {n}" for n in cmp.left_only + cmp.right_only]
    for name in cmp.common_files:
        if not filecmp.cmp(a / name, b / name, shallow=False):
            out.append(str(a / name))
    for name in cmp.common_dirs:
        out += diff_files(a / name, b / name)
    return out


@pytest.fixture
def case_copy(fixture_repo: Path, tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    shutil.copytree(fixture_repo, root)
    return root


def test_make_assets_leaves_no_diff(tmp_path: Path) -> None:
    # The generated files of the worktree are those that its assets give.
    for name in ("tools", "boards", "docs", "themes", "fonts", "art"):
        shutil.copytree(REPO / name, tmp_path / name)
    proc = generate(tmp_path)
    assert proc.returncode == 0, f"make assets fails on the worktree: {last_line(proc)}"
    changed = diff_files(REPO / GENERATED, tmp_path / GENERATED) + diff_files(REPO / "docs", tmp_path / "docs")
    assert changed == [], f"the generated files are out of date, run make assets: {changed}"


def replace(old: str, new: str, path: Path = LAYOUT) -> Callable[[Path], None]:
    def edit(root: Path) -> None:
        text = (root / path).read_text()
        assert old in text, f"{path} has {old!r}"
        (root / path).write_text(text.replace(old, new))
    return edit


def write_layout(text: str) -> Callable[[Path], None]:
    def edit(root: Path) -> None:
        (root / LAYOUT).write_text(text)
    return edit


def image(path: str, size: tuple[int, int]) -> Callable[[Path], None]:
    """Write a lit image of size at path, in the widgets folder."""
    def edit(root: Path) -> None:
        Image.new("1", size, 1).save(root / WIDGETS / path)
    return edit


def bad_font_folder(root: Path) -> None:
    shutil.copytree(root / "fonts" / FONT, root / "fonts/Bad-Name")


def bad_theme_name(root: Path) -> None:
    shutil.copy(root / LAYOUT, root / "themes/Skull-2.toml")


def bad_art_name(root: Path) -> None:
    shutil.copy(root / "art" / ART, root / "art/Eye-2.gif")


def same_art_name(root: Path) -> None:
    Image.new("1", (4, 4), 1).save(root / "art" / ART.replace(".gif", ".png"))


def default_theme(name: str) -> Callable[[Path], None]:
    def edit(root: Path) -> None:
        text = (root / KCONFIG).read_text()
        assert f'default "{THEME}"' in text
        (root / KCONFIG).write_text(text.replace(f'default "{THEME}"', f'default "{name}"'))
    return edit


def remove_description(root: Path) -> None:
    text = (root / LAYOUT).read_text()
    (root / LAYOUT).write_text(re.sub(r"^description = .*\n", "", text, flags=re.M))


SKULLS_BOX = '{ widget = "profiles_skulls", x = 0, y = 20, w = 68, h = 124 }'
BATTERY = '{ widget = "battery", x = 26, y = 18, w = 42, h = 16 }'
BAT = '{ text = "BAT", x = 0, y = 18, w = 25, h = 16 }'
WPM_CHART = '{ widget = "wpm_chart", x = 0, y = 66, w = 68, h = 35 }'
OUTPUT = '{ widget = "output", x = 30, y = 0, w = 38, h = 17 }'
ART_BOX = f'{{ widget = "art", file = "{ART}", x = 0, y = 34, w = {ART_SIZE[0]}, h = {ART_SIZE[1]} }}'
W, H = ART_SIZE

# Each case breaks the layout, an image or a font in one way. The generator
# must stop with a message that matches the pattern. N stands for a size
# that an icon of the repo gives.
CASES: dict[str, tuple[Callable[[Path], None], str]] = {
    "overlap": (
        replace(OUTPUT, OUTPUT.replace("x = 30", "x = 20")),
        re.escape(f"{THEME_FILE}: central: widget 'output' at (20, 0) overlaps text 'SIG'"),
    ),
    "off the screen": (
        replace('{ widget = "layer", x = 0, y = 145,', '{ widget = "layer", x = 0, y = 150,'),
        re.escape("widget 'layer' at (0, 150), 68 x 15 px, is not on the 68 x 160 px screen"),
    ),
    "unknown widget": (replace('{ widget = "layer",', '{ widget = "nope",'), "no widget 'nope'"),
    "art size": (
        replace(ART_BOX, ART_BOX.replace(f"w = {W}", f"w = {W - 8}")),
        re.escape(f"art '{ART}' is {W} x {H} px: give w = {W}, h = {H}"),
    ),
    "unknown art": (replace(f'file = "{ART}"', 'file = "nope.gif"'), re.escape("no art 'nope.gif' in art/")),
    "art without a file": (
        replace(ART_BOX, ART_BOX.replace(f' file = "{ART}",', "")),
        "file names the image of an art box, and an art box needs it",
    ),
    "file on a widget": (
        replace(BATTERY, BATTERY.replace(" }", f', file = "{ART}" }}')),
        "file names the image of an art box, and an art box needs it",
    ),
    "theme without a font": (replace(f'font = "{FONT}"\n', ""), re.escape('font = "<folder>" names the font of the widgets')),
    "theme without a description": (remove_description, re.escape('description = "<text>" gives one line about the theme')),
    "small profiles box": (
        replace('{ widget = "profiles", x = 0, y = 126, w = 68,', '{ widget = "profiles", x = 0, y = 126, w = 20,'),
        rf"the profiles images need {N} x {N} px, more than its box \(20 x 18\)",
    ),
    "align on a widget": (
        replace('{ widget = "layer", x = 0,', '{ widget = "layer", align = "center", x = 0,'),
        "align is for text only",
    ),
    "empty sections": (
        write_layout(f'description = "x"\nfont = "{FONT}"\ncentral = []\nperipheral = []\n'),
        re.escape("central = [...] is missing or has no boxes"),
    ),
    "grid without offset": (
        replace(WPM_CHART, WPM_CHART.replace("h = 35", "h = 2")),
        rf"the wpm_chart images need {N} x {N} px, more than its box \(68 x 2\)",
    ),
    "short battery box": (
        replace(BATTERY, BATTERY.replace("h = 16", "h = 11")),
        # The bolt sits on the baseline of the font: 16 - 4 = 12 px below the top.
        rf"the battery images need {N} x 12 px, more than its box \(42 x 11\)",
    ),
    "tall usb icon": (image("output/assets/usb.png", (22, 18)), rf"the output images need {N} x 18 px, more than its box \(38 x 17\)"),
    "wide bolt": (image("battery/assets/charging.png", (7, 9)), re.escape("widgets/battery/assets/charging.png is 7 px wide: at most 6 px fits")),
    "tall bolt": (
        image("battery/assets/charging.png", (5, 13)),
        re.escape(f"widgets/battery/assets/charging.png is 13 px tall: at most 12 px fits above the baseline of {FONT_NAME}"),
    ),
    "narrow gauge": (
        image("wpm/assets/gauge.png", (30, 17)),
        re.escape("widgets/wpm/assets/gauge.png is 30 x 17 px: the needle goes to (30, 6), off the icon"),
    ),
    "small profiles_skulls box": (
        replace(SKULLS_BOX, SKULLS_BOX.replace("h = 124", "h = 4"), Path(OTHER_FILE)),
        rf"{re.escape(OTHER_FILE)}: central: the profiles_skulls images need {N} x {N} px, more than its box \(68 x 4\)",
    ),
    "wide active skull": (
        image("profiles_skulls/assets/active.png", (60, 17)),
        rf"profiles_skulls: profiles_skulls_\w+ of profile {N} overlaps profiles_skulls_\w+ of profile {N} when profile {N} is active",
    ),
    "profile images of two sizes": (
        image("profiles/assets/active.png", (10, 9)),
        re.escape("widgets/profiles/assets: active.png and inactive.png must be the same size"),
    ),
    "font on a widget": (replace(BATTERY, BATTERY.replace(" }", f', font = "{FONT}" }}')), "font is for text only"),
    "unknown font": (replace(BAT, BAT.replace(" }", ', font = "nope" }')), "no font 'nope'"),
    "bad font folder name": (bad_font_folder, re.escape("fonts/Bad-Name: use a-z, 0-9 and _ in the name of a font folder")),
    "bad art name": (bad_art_name, re.escape("art/Eye-2.gif: use a-z, 0-9 and _ in the name of an art file")),
    "two art files with one name": (same_art_name, re.escape(f"have the same C name art_{Path(ART).stem}: rename one")),
    "bad theme name": (bad_theme_name, re.escape("themes/Skull-2.toml: use a-z, 0-9 and _ in the name of a theme")),
    "unknown default theme": (default_theme("nope"), re.escape(f"the default theme 'nope' is not in themes/: {OTHER}, {THEME}")),
}


@pytest.mark.parametrize("name", list(CASES))
def test_generator_refuses(case_copy: Path, name: str) -> None:
    edit, pattern = CASES[name]
    edit(case_copy)
    proc = generate(case_copy)
    assert proc.returncode != 0, f"{name}: the generator stops"
    assert re.search(pattern, last_line(proc)), f"{name}: {last_line(proc)}"


def test_screen_font_by_name_changes_nothing(fixture_repo: Path, case_copy: Path) -> None:
    # font = "<the font of the theme>" on a text box is the same as no font.
    replace(BAT, BAT.replace(" }", f', font = "{FONT}" }}'))(case_copy)
    proc = generate(case_copy)
    assert proc.returncode == 0, last_line(proc)
    assert diff_files(fixture_repo / GENERATED, case_copy / GENERATED) == [], "generated C: no change"
    central = f"docs/themes/{THEME}/central.png"
    assert filecmp.cmp(fixture_repo / central, case_copy / central, shallow=False), "central.png: no change"


def test_default_font_in_layout_c(case_copy: Path) -> None:
    # The BAT text of both halves in the default font, and SIG of the central half.
    sig = '{ text = "SIG", x = 0, y = 0, w = 25, h = 16 }'
    text = (case_copy / LAYOUT).read_text()
    assert text.count(BAT) == 2 and text.count(sig) == 2
    text = text.replace(BAT, BAT.replace(" }", ', font = "default" }'))
    text = text.replace(sig, sig.replace(" }", ', font = "default" }'), 1)
    (case_copy / LAYOUT).write_text(text)
    proc = generate(case_copy)
    assert proc.returncode == 0, last_line(proc)
    layout_c = (case_copy / GENERATED / THEME / "layout.c").read_text()
    assert ".font = LV_FONT_DEFAULT" in layout_c, "a text box in the default font uses LV_FONT_DEFAULT"
    asserts = [line for line in layout_c.splitlines() if "BUILD_ASSERT(IS_ENABLED(CONFIG_LV_FONT_DEFAULT_UNSCII_8)" in line]
    assert len(asserts) == 2, f"one BUILD_ASSERT for each half that uses the default font: {asserts}"


def test_new_theme(case_copy: Path) -> None:
    # A copy of a theme file is a new theme, with its own output and a row in the gallery.
    shutil.copy(case_copy / LAYOUT, case_copy / "themes/mine.toml")
    proc = generate(case_copy)
    assert proc.returncode == 0, last_line(proc)
    assert diff_files(case_copy / GENERATED / THEME, case_copy / GENERATED / "mine") == [], "the same C as the theme that it copies"
    assert diff_files(case_copy / "docs/themes" / THEME, case_copy / "docs/themes/mine") == [], "the same previews"
    themes = json.loads((case_copy / "docs/themes.json").read_text())
    assert themes == {"default": THEME, "themes": sorted([THEME, OTHER, "mine"])}, themes
    gallery = (case_copy / "docs/themes/README.md").read_text()
    assert '<img src="mine/central.png"' in gallery and f"`{THEME}` (the default)" in gallery, gallery


def test_editor_json(case_copy: Path) -> None:
    # Each widget with the images of its folder, also a widget that the theme
    # does not use, the art files and the fonts: the editor can add each one.
    index = json.loads((case_copy / f"docs/themes/{OTHER}/editor.json").read_text())
    widgets = index["widgets"]
    for folder in (p for p in (case_copy / WIDGETS).iterdir() if p.is_dir()):
        pngs = sorted(str(f.relative_to(case_copy)) for f in (folder / "assets").glob("*.png")) if (folder / "assets").is_dir() else []
        names = [n for n, w in widgets.items() if w["folder"] == str(folder.relative_to(case_copy))]
        assert names, f"{folder.name}: the index has its widgets"
        for n in names:
            assert widgets[n]["assets"] == pngs, f"{n}: the images of its folder: {widgets[n]['assets']}"
    used = {line.split('"')[1] for line in (case_copy / OTHER_FILE).read_text().splitlines() if "widget = " in line}
    unused = [n for n, w in widgets.items() if n not in used and w["min"]]
    assert unused and all(widgets[n]["shot"] for n in unused), f"a widget with images that the theme does not use has a preview: {unused}"
    assert index["art"] == [f"art/{ART}"], index["art"]
    fonts = sorted(p.name for p in (case_copy / "fonts").iterdir() if (p / "font.toml").is_file())
    assert sorted(index["fonts"]) == fonts and index["text_font"] == FONT, (sorted(index["fonts"]), index["text_font"])


def test_new_widget_image(case_copy: Path) -> None:
    # A new PNG in the assets/ folder of a widget is a new C image, <widget folder>_<file name>.
    Image.new("1", (5, 5), 1).save(case_copy / WIDGETS / "battery/assets/low.png")
    proc = generate(case_copy)
    assert proc.returncode == 0, last_line(proc)
    assert "battery_low" in (case_copy / GENERATED / "assets.h").read_text(), "assets.h declares battery_low"


def test_removed_theme(case_copy: Path) -> None:
    # The output of a theme goes when its file goes, and so does its row in the gallery.
    (case_copy / OTHER_FILE).unlink()
    proc = generate(case_copy)
    assert proc.returncode == 0, last_line(proc)
    assert not (case_copy / GENERATED / OTHER).exists(), f"generated/{OTHER}/ is removed"
    assert not (case_copy / "docs/themes" / OTHER).exists(), f"docs/themes/{OTHER}/ is removed"
    assert json.loads((case_copy / "docs/themes.json").read_text())["themes"] == [THEME]
    assert f"`{OTHER}`" not in (case_copy / "docs/themes/README.md").read_text(), "the gallery has no row for it"


@pytest.fixture(scope="module")
def gen_assets():
    """tools/gen_assets.py as a module, with no bytecode written into the repo."""
    spec = importlib.util.spec_from_file_location("gen_assets", REPO / "tools/gen_assets.py")
    module = importlib.util.module_from_spec(spec)
    old, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = old
    return module


@pytest.mark.parametrize(
    ("rgba", "lit"),
    [
        ((210, 34, 68, 255), 1),
        ((255, 255, 255, 255), 1),
        ((100, 100, 100, 255), 0),
        ((255, 255, 255, 127), 0),
        ((0, 0, 0, 255), 0),
    ],
    ids=["red is lit", "white is lit", "dark gray is not lit", "alpha below 128 is not lit", "black is not lit"],
)
def test_to_1bit(gen_assets, rgba: tuple[int, int, int, int], lit: int) -> None:
    out = gen_assets.to_1bit(Image.new("RGBA", (1, 1), rgba))
    assert out.mode == "1" and (1 if out.getpixel((0, 0)) else 0) == lit, f"{rgba} gives {out.getpixel((0, 0))}"
