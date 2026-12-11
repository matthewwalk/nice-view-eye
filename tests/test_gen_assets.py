"""tools/gen_assets.py, run by uv in a copy of the repo.

The no-diff test uses the worktree as it is. The other tests use the
themes, the fonts and the widget folders of the last commit, so that art
that is not committed yet does not change them. The cases change the eye
theme, unless they name another theme.
"""

import filecmp
import importlib.util
import json
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from PIL import Image

from conftest import REPO, extract_head

SHIELD = Path("boards/shields/nice_view_themes")
GENERATED = SHIELD / "generated"
WIDGETS = SHIELD / "widgets"
LAYOUT = Path("themes/eye.toml")
SKULLS = Path("themes/skulls.toml")
KCONFIG = SHIELD / "Kconfig.defconfig"
ASSETS = ("themes", "fonts", "art", str(WIDGETS))  # the files that a user changes


def copy_repo(dest: Path, head_assets: bool) -> Path:
    """Copy the repo files of the generator into dest, with ASSETS of the worktree or of HEAD."""
    for name in ("tools", "boards", "docs", "themes", "fonts", "art"):
        shutil.copytree(REPO / name, dest / name)
    if head_assets:
        for name in ASSETS:
            shutil.rmtree(dest / name)
        extract_head(dest, *ASSETS)
    return dest


def generate(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["uv", "run", "--quiet", "--locked", "tools/gen_assets.py"],
        cwd=root, capture_output=True, text=True, timeout=300,
    )


def last_line(proc: subprocess.CompletedProcess[str]) -> str:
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


@pytest.fixture(scope="module")
def head_copy(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A copy with the assets of HEAD, generated once: the baseline of the cases."""
    root = copy_repo(tmp_path_factory.mktemp("head"), head_assets=True)
    proc = generate(root)
    assert proc.returncode == 0, f"the generator accepts the assets of HEAD: {last_line(proc)}"
    return root


@pytest.fixture
def case_copy(head_copy: Path, tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    shutil.copytree(head_copy, root)
    return root


def test_make_assets_leaves_no_diff(tmp_path: Path) -> None:
    root = copy_repo(tmp_path, head_assets=False)
    proc = generate(root)
    assert proc.returncode == 0, f"make assets fails on the worktree: {last_line(proc)}"
    changed = diff_files(REPO / GENERATED, root / GENERATED) + diff_files(REPO / "docs", root / "docs")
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
    shutil.copytree(root / "fonts/alkhemikal", root / "fonts/Bad-Name")


def bad_theme_name(root: Path) -> None:
    shutil.copy(root / LAYOUT, root / "themes/Skull-2.toml")


def bad_art_name(root: Path) -> None:
    shutil.copy(root / "art/eye.gif", root / "art/Eye-2.gif")


def same_art_name(root: Path) -> None:
    Image.new("1", (4, 4), 1).save(root / "art/eye.png")


def default_theme(name: str) -> Callable[[Path], None]:
    def edit(root: Path) -> None:
        text = (root / KCONFIG).read_text()
        assert 'default "eye"' in text
        (root / KCONFIG).write_text(text.replace('default "eye"', f'default "{name}"'))
    return edit


SKULLS_BOX = '{ widget = "profiles_skulls", x = 0, y = 103, w = 68, h = 38 }'

# Each case breaks the layout, an image or a font in one way. The generator
# must stop with the message.
BATTERY = '{ widget = "battery", x = 26, y = 18, w = 42, h = 16 }'
BAT = '{ text = "BAT", x = 0, y = 18, w = 25, h = 16 }'
WPM_CHART = '{ widget = "wpm_chart", x = 0, y = 64, w = 68, h = 35 }'
EYE = '{ widget = "art", file = "eye.gif", x = 0, y = 34, w = 68, h = 126 }'

CASES: dict[str, tuple[Callable[[Path], None], str]] = {
    "overlap": (
        replace('{ widget = "output", x = 43, y = 0,', '{ widget = "output", x = 20, y = 0,'),
        "themes/eye.toml: central: widget 'output' at (20, 0) overlaps text 'SIG'",
    ),
    "off the screen": (
        replace('{ widget = "layer", x = 0, y = 145,', '{ widget = "layer", x = 0, y = 150,'),
        "widget 'layer' at (0, 150), 68 x 15 px, is not on the 68 x 160 px screen",
    ),
    "unknown widget": (replace('{ widget = "layer",', '{ widget = "gauge",'), "no widget 'gauge'"),
    "art size": (
        replace(EYE, EYE.replace("w = 68", "w = 60")),
        "art 'eye.gif' is 68 x 126 px: give w = 68, h = 126",
    ),
    "unknown art": (replace('file = "eye.gif"', 'file = "nope.gif"'), "no art 'nope.gif' in art/"),
    "art without a file": (
        replace(EYE, EYE.replace(' file = "eye.gif",', "")),
        "file names the image of an art box, and an art box needs it",
    ),
    "file on a widget": (
        replace(BATTERY, BATTERY.replace(" }", ', file = "eye.gif" }')),
        "file names the image of an art box, and an art box needs it",
    ),
    "theme without a font": (replace('font = "alkhemikal"\n', ""), 'font = "<folder>" names the font of the widgets'),
    "small profiles box": (
        replace('{ widget = "profiles", x = 0, y = 126, w = 68,', '{ widget = "profiles", x = 0, y = 126, w = 40,'),
        "the profiles images need 57 x 9 px, more than its box (40 x 9)",
    ),
    "align on a widget": (
        replace('{ widget = "layer", x = 0,', '{ widget = "layer", align = "center", x = 0,'),
        "align is for text only",
    ),
    "misspelled section": (replace("\ncentral = [", "\ncentrl = ["), "unknown keys ['centrl']"),
    "empty sections": (write_layout('font = "alkhemikal"\ncentral = []\nperipheral = []\n'), "central = [...] is missing or has no boxes"),
    "grid without offset": (
        replace(WPM_CHART, WPM_CHART.replace("h = 35", "h = 33")),
        "the wpm_chart images need 67 x 34 px, more than its box (68 x 33)",
    ),
    "short battery box": (
        replace(BATTERY, BATTERY.replace("h = 16", "h = 11")),
        "the battery images need 7 x 12 px, more than its box (42 x 11)",
    ),
    "tall narrow usb icon": (image("output/assets/usb.png", (22, 16)), "the output images need 24 x 16 px, more than its box (24 x 15)"),
    "wide bolt": (image("battery/assets/charging.png", (7, 9)), "widgets/battery/assets/charging.png is 7 px wide: at most 6 px fits"),
    "tall bolt": (
        image("battery/assets/charging.png", (5, 13)),
        "widgets/battery/assets/charging.png is 13 px tall: at most 12 px fits above the baseline of Alkhemikal",
    ),
    "narrow gauge": (
        image("wpm/assets/gauge.png", (30, 17)),
        "widgets/wpm/assets/gauge.png is 30 x 17 px: the needle goes to (30, 6), off the icon",
    ),
    "small profiles_skulls box": (
        replace(SKULLS_BOX, SKULLS_BOX.replace("h = 38", "h = 20"), SKULLS),
        "themes/skulls.toml: central: the profiles_skulls images need 60 x 38 px, more than its box (68 x 20)",
    ),
    "wide active skull": (
        image("profiles_skulls/assets/active.png", (34, 17)),
        "profiles_skulls: profiles_skulls_active of profile 1 overlaps profiles_skulls_inactive of profile 3 when profile 1 is active",
    ),
    "wide indicator": (
        image("profiles_skulls/assets/indicator.png", (14, 2)),
        "profiles_skulls: profiles_skulls_inactive of profile 1 overlaps profiles_skulls_indicator of profile 2 when profile 2 is active",
    ),
    "profile images of two sizes": (
        image("profiles/assets/active.png", (10, 9)),
        "widgets/profiles/assets: active.png and inactive.png must be the same size",
    ),
    "font on a widget": (replace(BATTERY, BATTERY.replace(" }", ', font = "alkhemikal" }')), "font is for text only"),
    "unknown font": (replace(BAT, BAT.replace(" }", ', font = "nope" }')), "no font 'nope'"),
    "bad font folder name": (bad_font_folder, "fonts/Bad-Name: use a-z, 0-9 and _ in the name of a font folder"),
    "bad art name": (bad_art_name, "art/Eye-2.gif: use a-z, 0-9 and _ in the name of an art file"),
    "two art files with one name": (same_art_name, "have the same C name art_eye: rename one"),
    "bad theme name": (bad_theme_name, "themes/Skull-2.toml: use a-z, 0-9 and _ in the name of a theme"),
    "unknown default theme": (default_theme("nope"), "the default theme 'nope' is not in themes/: eye, gem, skulls"),
}


@pytest.mark.parametrize("name", list(CASES))
def test_generator_refuses(case_copy: Path, name: str) -> None:
    edit, message = CASES[name]
    edit(case_copy)
    proc = generate(case_copy)
    assert proc.returncode != 0, f"{name}: the generator stops"
    assert message in last_line(proc), f"{name}: {last_line(proc)}"


def test_screen_font_by_name_changes_nothing(head_copy: Path, case_copy: Path) -> None:
    # font = "alkhemikal" names the folder of screen_font, the default of a text box.
    replace(BAT, BAT.replace(" }", ', font = "alkhemikal" }'))(case_copy)
    proc = generate(case_copy)
    assert proc.returncode == 0, last_line(proc)
    assert diff_files(head_copy / GENERATED, case_copy / GENERATED) == [], "generated C: no change"
    central = "docs/themes/eye/central.png"
    assert filecmp.cmp(head_copy / central, case_copy / central, shallow=False), "central.png: no change"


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
    layout_c = (case_copy / GENERATED / "eye/layout.c").read_text()
    assert ".font = LV_FONT_DEFAULT" in layout_c, "a text box in the default font uses LV_FONT_DEFAULT"
    asserts = [line for line in layout_c.splitlines() if "BUILD_ASSERT(IS_ENABLED(CONFIG_LV_FONT_DEFAULT_UNSCII_8)" in line]
    assert len(asserts) == 2, f"one BUILD_ASSERT for each half that uses the default font: {asserts}"


def test_new_theme(case_copy: Path) -> None:
    # A copy of a theme file is a new theme, with its own output.
    shutil.copy(case_copy / LAYOUT, case_copy / "themes/mine.toml")
    proc = generate(case_copy)
    assert proc.returncode == 0, last_line(proc)
    assert diff_files(case_copy / GENERATED / "eye", case_copy / GENERATED / "mine") == [], "the same C as the eye theme"
    assert diff_files(case_copy / "docs/themes/eye", case_copy / "docs/themes/mine") == [], "the same previews as the eye theme"
    themes = json.loads((case_copy / "docs/themes.json").read_text())
    assert themes == {"default": "eye", "themes": ["eye", "gem", "mine", "skulls"]}, themes


def test_editor_json(case_copy: Path) -> None:
    # Each widget, with its images, and the art files: the editor can add a
    # widget that the theme does not use, with its preview.
    index = json.loads((case_copy / "docs/themes/skulls/editor.json").read_text())
    profiles = index["widgets"]["profiles"]
    assert profiles["min"] == [57, 9] and profiles["shot"] is not None, profiles
    assert profiles["assets"] == [f"{WIDGETS}/profiles/assets/active.png", f"{WIDGETS}/profiles/assets/inactive.png"], profiles
    assert "art/eye.gif" in index["art"], index["art"]
    assert index["text_font"] == "alkhemikal" and index["fonts"]["alkhemikal"]["sheet"] == "fonts/alkhemikal/sheet.png"


def test_new_widget_image(case_copy: Path) -> None:
    # A new PNG in the assets/ folder of a widget is a new C image, <widget folder>_<file name>.
    Image.new("1", (5, 5), 1).save(case_copy / WIDGETS / "battery/assets/low.png")
    proc = generate(case_copy)
    assert proc.returncode == 0, last_line(proc)
    assert "battery_low" in (case_copy / GENERATED / "assets.h").read_text(), "assets.h declares battery_low"


def test_removed_theme(case_copy: Path) -> None:
    # The output of a theme goes when its file goes.
    (case_copy / SKULLS).unlink()
    proc = generate(case_copy)
    assert proc.returncode == 0, last_line(proc)
    assert not (case_copy / GENERATED / "skulls").exists(), "generated/skulls/ is removed"
    assert not (case_copy / "docs/themes/skulls").exists(), "docs/themes/skulls/ is removed"
    assert json.loads((case_copy / "docs/themes.json").read_text())["themes"] == ["eye", "gem"]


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
