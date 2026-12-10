"""tools/gen_assets.py, run by uv in a copy of the repo.

The no-diff test uses the worktree as it is. The other tests use assets/ of
the last commit, so that art that is not committed yet does not change them.
"""

import filecmp
import importlib.util
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from PIL import Image

from conftest import REPO, extract_head

GENERATED = Path("boards/shields/nice_view_eye/generated")
LAYOUT = Path("assets/layout.toml")


def copy_repo(dest: Path, head_assets: bool) -> Path:
    """Copy tools/, boards/ and docs/ of the worktree into dest, with assets/ of the worktree or of HEAD."""
    for name in ("tools", "boards", "docs"):
        shutil.copytree(REPO / name, dest / name)
    if head_assets:
        extract_head(dest, "assets")
    else:
        shutil.copytree(REPO / "assets", dest / "assets")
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
    """A copy with assets/ of HEAD, generated once: the baseline of the cases."""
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


def replace(old: str, new: str) -> Callable[[Path], None]:
    def edit(root: Path) -> None:
        text = (root / LAYOUT).read_text()
        assert old in text, f"the layout has {old!r}"
        (root / LAYOUT).write_text(text.replace(old, new))
    return edit


def write_layout(text: str) -> Callable[[Path], None]:
    def edit(root: Path) -> None:
        (root / LAYOUT).write_text(text)
    return edit


def icon(name: str, size: tuple[int, int]) -> Callable[[Path], None]:
    def edit(root: Path) -> None:
        Image.new("1", size, 1).save(root / "assets/icons" / name)
    return edit


def bad_font_folder(root: Path) -> None:
    shutil.copytree(root / "assets/fonts/alkhemikal", root / "assets/fonts/Bad-Name")


# Each case breaks the layout, an icon or a font in one way. The generator
# must stop with the message.
BATTERY = '{ widget = "battery", x = 26, y = 18, w = 42, h = 16 }'
BAT = '{ text = "BAT", x = 0, y = 18, w = 25, h = 16 }'
WPM_CHART = '{ widget = "wpm_chart", x = 0, y = 64, w = 68, h = 35 }'

CASES: dict[str, tuple[Callable[[Path], None], str]] = {
    "overlap": (
        replace('{ widget = "output", x = 43, y = 0,', '{ widget = "output", x = 20, y = 0,'),
        "widget 'output' at (20, 0) overlaps text 'SIG'",
    ),
    "off the screen": (
        replace('{ widget = "layer", x = 0, y = 145,', '{ widget = "layer", x = 0, y = 150,'),
        "widget 'layer' at (0, 150), 68 x 15 px, is not on the 68 x 160 px screen",
    ),
    "unknown widget": (replace('{ widget = "layer",', '{ widget = "gauge",'), "no widget 'gauge'"),
    "image size": (
        replace("w = 68, h = 126 }", "w = 60, h = 126 }"),
        "image 'peripheral_art' is 68 x 126 px: give w = 68, h = 126",
    ),
    "small profiles box": (
        replace('{ widget = "profiles", x = 0, y = 126, w = 68,', '{ widget = "profiles", x = 0, y = 126, w = 40,'),
        "the profiles icons need 57 x 9 px, more than its box (40 x 9)",
    ),
    "align on a widget": (
        replace('{ widget = "layer", x = 0,', '{ widget = "layer", align = "center", x = 0,'),
        "align is for text only",
    ),
    "misspelled section": (replace("\ncentral = [", "\ncentrl = ["), "unknown sections ['centrl']"),
    "empty sections": (write_layout("central = []\nperipheral = []\n"), "central = [...] is missing or has no boxes"),
    "grid without offset": (
        replace(WPM_CHART, WPM_CHART.replace("h = 35", "h = 33")),
        "the wpm_chart icons need 67 x 34 px, more than its box (68 x 33)",
    ),
    "short battery box": (
        replace(BATTERY, BATTERY.replace("h = 16", "h = 11")),
        "the battery icons need 7 x 12 px, more than its box (42 x 11)",
    ),
    "tall narrow usb icon": (icon("usb.png", (22, 16)), "the output icons need 24 x 16 px, more than its box (24 x 15)"),
    "wide bolt": (icon("bolt.png", (7, 9)), "battery_icon_charging is 7 px wide: at most 6 px fits"),
    "small profiles_skulls box": (
        replace('{ widget = "profiles", x = 0, y = 126, w = 68, h = 9 }', '{ widget = "profiles_skulls", x = 0, y = 117, w = 68, h = 20 }'),
        "the profiles_skulls icons need 60 x 38 px, more than its box (68 x 20)",
    ),
    "wide active skull": (
        icon("skull_active.png", (34, 17)),
        "profiles_skulls: skull_icon_active of profile 1 overlaps skull_icon_inactive of profile 3 when profile 1 is active",
    ),
    "wide indicator": (
        icon("caret.png", (14, 2)),
        "profiles_skulls: skull_icon_inactive of profile 1 overlaps profile_indicator of profile 2 when profile 2 is active",
    ),
    "font on a widget": (replace(BATTERY, BATTERY.replace(" }", ', font = "alkhemikal" }')), "font is for text only"),
    "unknown font": (replace(BAT, BAT.replace(" }", ', font = "nope" }')), "no font 'nope'"),
    "bad font folder name": (bad_font_folder, "assets/fonts/Bad-Name: use a-z, 0-9 and _ in the name of a font folder"),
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
    assert filecmp.cmp(head_copy / "docs/central.png", case_copy / "docs/central.png", shallow=False), "central.png: no change"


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
    layout_c = (case_copy / GENERATED / "layout.c").read_text()
    assert ".font = LV_FONT_DEFAULT" in layout_c, "a text box in the default font uses LV_FONT_DEFAULT"
    asserts = [line for line in layout_c.splitlines() if "BUILD_ASSERT(IS_ENABLED(CONFIG_LV_FONT_DEFAULT_UNSCII_8)" in line]
    assert len(asserts) == 2, f"one BUILD_ASSERT for each half that uses the default font: {asserts}"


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
