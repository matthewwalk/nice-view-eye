"""Art from outside the art folder is copied into the repo folder on Save layout.

The private file system of the page (OPFS) stands in for the repo folder.
"""

from conftest import ART, ART_DIR, DOT, THEME_FILE, Editor


def test_new_art_is_copied_into_the_art_folder(editor: Editor) -> None:
    ed = editor
    ed.goto()
    page = ed.page

    # The repo folder: the art folder with one file in it, still.png (a 9 x 9
    # PNG). Downloads/ is outside it.
    ed.js("""async ([dir, icon, art]) => {
      const root = await navigator.storage.getDirectory();
      for await (const name of root.keys()) await root.removeEntry(name, { recursive: true });
      const put = async (path, url) => {
        const out = await (await handleAt(root, path, true)).createWritable();
        await out.write(await (await fetch(url)).blob());
        await out.close();
      };
      await put("Downloads/My Skull.gif", `/${dir}/${art}`);
      await put(`${dir}/still.png`, `/${icon}`);
      layout.dir = root;
      layout.read = dirReader(root);  // as Open repo does
      window.pickAt = async (path) => { window.showOpenFilePicker = async () => [await handleAt(root, path)]; };
    }""", [ART_DIR, DOT, ART])

    # New art from a file outside the art folder: it gets a C name in the art folder.
    ed.js("() => pickAt('Downloads/My Skull.gif')")
    ed.start("newArt()")
    page.select_option("#artFrom", "file")
    page.click("#artPick")
    page.wait_for_function("() => $('artFile').textContent === 'My Skull.gif'")
    assert page.input_value("#artName") == "my_skull", "the name comes from the file name, as a C name"
    page.click('#artDialog button[value="ok"]')
    page.click("#shrinkOk")
    ed.finish()
    assert "my_skull.gif" in ed.js("() => artFiles()"), "the art is my_skull.gif in the art folder, not in Downloads/"
    assert ed.js("() => newFiles().map(([p]) => p).join()") == f"{ART_DIR}/my_skull.gif", "the copy is a new file until Save layout"

    # Save layout writes the copy and the theme file into the repo folder.
    ed.js("() => saveLayout()")
    page.wait_for_function("() => newFiles().length === 0")
    saved = ed.js("""async ([dir, art, themeFile]) => {
      const root = await navigator.storage.getDirectory();
      const read = async (p) => (await handleAt(root, p)).getFile();
      const copy = await read(`${dir}/my_skull.gif`);
      const orig = await (await fetch(`/${dir}/${art}`)).blob();
      const a = loadGif(await copy.arrayBuffer()), b = loadGif(await orig.arrayBuffer());
      return {
        same: a.w === b.w && a.h === b.h && a.frames.length === b.frames.length
          && a.frames.every((f, i) => f.every((v, k) => v === b.frames[i][k])) && a.durations.join() === b.durations.join(),
        w: b.w,
        theme: await (await read(themeFile)).text(),
        message: layout.message,
      };
    }""", [ART_DIR, ART, THEME_FILE])
    assert saved["same"], "Save layout writes the art into the art folder with the same frames and durations"
    assert f'file = "{ART}"' in saved["theme"], "Save layout writes the theme file"
    assert saved["message"].startswith("Saved") and f"{ART_DIR}/my_skull.gif" in saved["message"], (
        f"the status names the copy: {saved['message']}"
    )
    assert ed.js("([p, w]) => { const f = layout.files[p]; return !f.blob && f.w === w; }", [f"{ART_DIR}/my_skull.gif", saved["w"]]), (
        "after the save the editor reads the copy as a repo file"
    )

    # Choose in an art box: a file of the art folder is used where it is.
    ed.js("() => setHalf('peripheral')")
    page.click(f'#boxList div:has-text("{ART}")')
    ed.js(f"() => pickAt('{ART_DIR}/still.png')")
    page.click('#artList button:has-text("Choose...")')
    page.wait_for_function("() => selBox()?.file === 'still.png'")
    assert ed.js("() => newFiles().length") == 0, "a file of the art folder is not copied"
    assert ed.js("() => problems(curBoxes()).size") == 0, "the box has the size of its new art"
    theme = ed.js("() => layoutText()")
    assert '{ widget = "art", file = "still.png", x = 0, y = 34, w = 9, h = 9 },' in theme, "the box line names the file and its size"
    assert ed.dialogs == [], f"no dialogs {ed.dialogs}"

    # Frames in a PNG of the art folder: Save in Pixels writes a GIF with a
    # name of its own (still.gif would have the C name of still.png),
    # and the box shows it.
    page.click('#artList button:has-text("Edit")')
    page.wait_for_function("() => document.body.classList.contains('pixels')")
    ed.js("() => { addFrame(true); return save(false); }")
    page.wait_for_function("() => !state.dirty")
    assert ed.dialogs and "still_2.gif" in ed.dialogs[-1], ed.dialogs
    gif = ed.js("""async (p) => { const root = await navigator.storage.getDirectory();
      return loadGif(await (await (await handleAt(root, p)).getFile()).arrayBuffer()).frames.length; }""", f"{ART_DIR}/still_2.gif")
    assert gif == 2, f"the GIF has the 2 frames: {gif}"
    assert ed.js("() => layout.boxes.peripheral.find(isArt).file") == "still_2.gif", "the box shows the GIF"
    assert "still_2.gif" in ed.js("() => artFiles()") and ed.js("() => newFiles().length") == 0, "the GIF is a repo file"
