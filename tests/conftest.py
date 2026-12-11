"""Fixtures for the tests of tools/pixel_editor.html and tools/gen_assets.py.

The browser tests serve a site on 127.0.0.1 (read-only) and run the editor
in Google Chrome, headless. The site has tools/ of the worktree, and the
files that the editor reads (docs/, themes/, fonts/, art/ and the widget
folders)
as the last commit has them, so that art that is not committed yet does not
change the checks. Each test gets a new browser context, so
localStorage (where the editor keeps the Shrink target) starts empty.
"""

import functools
import http.server
import io
import subprocess
import tarfile
import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from PIL import Image
from playwright.sync_api import Browser, Dialog, Download, Error, Page, sync_playwright

REPO = Path(__file__).resolve().parent.parent
WIDGETS = "boards/shields/nice_view_themes/widgets"
ART_DIR = "art"
EDITOR_PATH = "/tools/pixel_editor.html"
SCREEN_W, SCREEN_H = 68, 160


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "viewport(width, height): the size of the browser page")


def extract_head(dest: Path, *paths: str) -> None:
    """Write paths (folders of the repo) as the last commit has them into dest."""
    tar = subprocess.run(["git", "-C", str(REPO), "archive", "--format=tar", "HEAD", *paths], check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(dest, filter="data")


@pytest.fixture(scope="session")
def site(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The served folder: tools/ of the worktree, the rest of HEAD."""
    root = tmp_path_factory.mktemp("site")
    extract_head(root, "docs", "themes", "fonts", "art", WIDGETS)
    (root / "tools").symlink_to(REPO / "tools", target_is_directory=True)
    return root


class _Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass


@pytest.fixture(scope="session")
def base_url(site: Path) -> Iterator[str]:
    """The site, served on a free port of 127.0.0.1. The server only reads files."""
    handler = functools.partial(_Handler, directory=str(site))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


@pytest.fixture(scope="session")
def browser() -> Iterator[Browser]:
    with sync_playwright() as pw:
        try:
            chrome = pw.chromium.launch(channel="chrome", headless=True)
        except Error as e:
            pytest.fail(f"Install Google Chrome. The browser tests run the editor in it.\n{e}")
        yield chrome
        chrome.close()


@dataclass
class Editor:
    """The editor in one page, with the page errors and the dialog messages."""

    page: Page
    url: str
    site: Path  # the served folder: read the repo files here, not in the worktree
    errors: list[str] = field(default_factory=list)
    dialogs: list[str] = field(default_factory=list)
    accept_confirm: bool = True

    def on_dialog(self, d: Dialog) -> None:
        self.dialogs.append(d.message)
        if d.type == "confirm" and self.accept_confirm:
            d.accept()
        else:
            d.dismiss()

    def goto(self) -> None:
        """Open the editor and wait for the box list of the central half."""
        self.page.goto(self.url + EDITOR_PATH)
        self.page.wait_for_function("() => document.querySelectorAll('#boxList div').length > 0")

    def js(self, expression: str, arg: Any = None) -> Any:
        return self.page.evaluate(expression, arg)

    def start(self, call: str) -> None:
        """Start an async editor call (for example `newArt()`) and do not wait for it."""
        self.page.evaluate(f"() => {{ window.__running = (async () => {call})(); }}")

    def finish(self) -> Any:
        """Wait for the call that start() began, and give its result."""
        return self.page.evaluate("() => window.__running")

    def downloads(self, n: int, act: Callable[[], Any]) -> dict[str, str]:
        """Do act, then give the n downloads that it makes: file name -> text."""
        got: list[Download] = []

        def on_download(d: Download) -> None:
            got.append(d)

        self.page.on("download", on_download)
        try:
            act()
            for _ in range(200):
                if len(got) >= n:
                    break
                self.page.wait_for_timeout(100)
        finally:
            self.page.remove_listener("download", on_download)
        assert len(got) == n, f"expected {n} downloads, got {[d.suggested_filename for d in got]}"
        return {d.suggested_filename: Path(d.path()).read_text(errors="replace") for d in got}

    def download(self, act: Callable[[], Any]) -> tuple[str, str]:
        """Do act, then give the name and the text of the one download that it makes."""
        with self.page.expect_download() as info:
            act()
        d = info.value
        return d.suggested_filename, Path(d.path()).read_text()


@pytest.fixture
def editor(browser: Browser, base_url: str, site: Path, request: pytest.FixtureRequest) -> Iterator[Editor]:
    """A new page in a new context. The test calls editor.goto() after it sets its routes."""
    marker = request.node.get_closest_marker("viewport")
    width, height = marker.args if marker else (1300, 900)
    context = browser.new_context(accept_downloads=True, viewport={"width": width, "height": height})
    page = context.new_page()
    ed = Editor(page, base_url, site)
    page.on("pageerror", lambda e: ed.errors.append(str(e)))
    page.on("dialog", ed.on_dialog)
    yield ed
    context.close()
    assert ed.errors == [], f"no page errors {ed.errors}"


# --- Sample art

RED = (210, 34, 68)
ART_MS = 90


@dataclass
class SampleArt:
    """Art for the Shrink and crop dialog, made at test time."""

    gif: Path            # 2 x 2 px blocks: white eye frames, then red frames of taller art
    gif_size: tuple[int, int]
    gif_frames: int
    white_frames: list[int]
    red_frames: list[int]
    red_lit: list[int]   # lit art pixels of each red frame
    union_box: tuple[int, int]  # w, h in art pixels of the lit pixels of all frames
    pngs: dict[str, Path]  # f1.png, f2.png, f3.png: dots on a 2.25 px grid
    png_lit: list[int]   # lit art pixels of f1, f2, f3


def _eye_bits(site: Path) -> Image.Image:
    """Frame 0 of the eye art, 1 bit, lit = 1."""
    with Image.open(site / ART_DIR / "eye.gif") as eye:
        eye.seek(0)
        rgba = eye.convert("RGBA")
    out = Image.new("1", rgba.size, 0)
    for y in range(rgba.height):
        for x in range(rgba.width):
            r, g, b, a = rgba.getpixel((x, y))
            if a >= 128 and max(r, g, b) >= 128:
                out.putpixel((x, y), 1)
    return out


def _sample_gif(path: Path, site: Path) -> dict[str, Any]:
    # 100 x 210 art pixels, each a 2 x 2 px block: 200 x 420 px.
    aw, ah = 100, 210
    eye = _eye_bits(site)
    ew, eh = eye.size
    # The red art: rings of 80 x 190 art pixels, taller than the display at
    # a shrink of 2. Each frame has its own number of rings.
    rw, rh = 80, 190
    frames: list[list[list[int]]] = []  # 0 background, 1 white, 2 red
    white, red, red_lit = [], [], []
    for k in range(3):
        cells = [[0] * aw for _ in range(ah)]
        ox, oy = (aw - ew) // 2 + k - 1, (ah - eh) // 2
        for y in range(eh):
            for x in range(ew):
                if eye.getpixel((x, y)):
                    cells[oy + y][ox + x] = 1
        white.append(len(frames))
        frames.append(cells)
    for k in range(3):
        cells = [[0] * aw for _ in range(ah)]
        ox, oy = (aw - rw) // 2, (ah - rh) // 2
        lit = 0
        for y in range(rh):
            for x in range(rw):
                ring = min(x, y, rw - 1 - x, rh - 1 - y)
                if ring % (k + 2) == 0 or (x + y) % 7 == k:
                    cells[oy + y][ox + x] = 2
                    lit += 1
        red.append(len(frames))
        red_lit.append(lit)
        frames.append(cells)
    palette = [0, 0, 0, 255, 255, 255, *RED] + [0] * (256 - 3) * 3
    images = []
    for cells in frames:
        im = Image.new("P", (aw * 2, ah * 2), 0)
        im.putpalette(palette)
        for y in range(ah):
            for x in range(aw):
                if cells[y][x]:
                    im.paste(cells[y][x], (2 * x, 2 * y, 2 * x + 2, 2 * y + 2))
        images.append(im)
    images[0].save(path, save_all=True, append_images=images[1:], duration=ART_MS, loop=0, optimize=False)
    xs = [x for cells in frames for row in cells for x, v in enumerate(row) if v]
    ys = [y for cells in frames for y, row in enumerate(cells) if any(row)]
    return {
        "gif_size": (aw * 2, ah * 2),
        "gif_frames": len(frames),
        "white_frames": white,
        "red_frames": red,
        "red_lit": red_lit,
        "union_box": (max(xs) - min(xs) + 1, max(ys) - min(ys) + 1),
    }


def _dot_png(path: Path, rows: int) -> int:
    """A checker of lit art pixels, 40 x 60 cells, only in the first rows.

    Each lit art pixel is a 2 x 2 px dot at floor(i * 2.25), floor(j * 2.25),
    so the art has a pixel size of 2.25. Gives the number of lit art pixels.
    """
    cw, ch = 40, 60
    im = Image.new("RGB", (int(cw * 2.25) + 2, int(ch * 2.25) + 2), (0, 0, 0))
    lit = 0
    for j in range(ch):
        for i in range(cw):
            if (i + j) % 2 == 0 and j < rows:
                x, y = int(i * 2.25), int(j * 2.25)
                im.paste((255, 255, 255), (x, y, x + 2, y + 2))
                lit += 1
    im.save(path)
    return lit


@pytest.fixture(scope="session")
def sample_art(tmp_path_factory: pytest.TempPathFactory, site: Path) -> SampleArt:
    d = tmp_path_factory.mktemp("art")
    info = _sample_gif(d / "skull_runes.gif", site)
    pngs, png_lit = {}, []
    for n, rows in ((1, 20), (2, 40), (3, 60)):
        pngs[f"f{n}.png"] = d / f"f{n}.png"
        png_lit.append(_dot_png(pngs[f"f{n}.png"], rows))
    return SampleArt(gif=d / "skull_runes.gif", pngs=pngs, png_lit=png_lit, **info)
