"""A file from outside assets/ is copied into the repo folder on Save layout.

The private file system of the page (OPFS) stands in for the repo folder.
"""

from conftest import Editor


def test_new_file_is_copied_into_assets(editor: Editor) -> None:
    ed = editor
    ed.goto()
    page = ed.page

    # The repo folder: assets/ with one icon in it. Downloads/ is outside assets/.
    ed.js("""async () => {
      const root = await navigator.storage.getDirectory();
      for await (const name of root.keys()) await root.removeEntry(name, { recursive: true });
      const put = async (path, url) => {
        const out = await (await handleAt(root, path, true)).createWritable();
        await out.write(await (await fetch(url)).blob());
        await out.close();
      };
      await put("Downloads/My Skull.gif", "/assets/art/eye.gif");
      await put("assets/icons/eye_open.png", "/assets/icons/eye_open.png");
      layout.dir = root;
      window.pickAt = async (path) => { window.showOpenFilePicker = async () => [await handleAt(root, path)]; };
    }""")

    # New asset from a file outside assets/: it gets a path in assets/art/.
    ed.js("() => pickAt('Downloads/My Skull.gif')")
    ed.start("newAsset()")
    page.select_option("#assetFrom", "file")
    page.select_option("#assetKind", "art")
    page.click("#assetPick")
    page.wait_for_function("() => $('assetFile').textContent === 'My Skull.gif'")
    page.click('#assetDialog button[value="ok"]')
    page.click("#shrinkOk")
    ed.finish()
    assert ed.js("() => entryOf('my_skull')?.path") == "art/My_Skull.gif", "the role points at a copy in assets/art/, not at Downloads/"
    assert ed.js("() => newFiles().map(([p]) => p).join()") == "assets/art/My_Skull.gif", "the copy is a new file until Save layout"

    # Save layout writes the copy and the manifest into the repo folder.
    ed.js("() => saveLayout()")
    page.wait_for_function("() => newFiles().length === 0")
    saved = ed.js("""async () => {
      const root = await navigator.storage.getDirectory();
      const read = async (p) => (await handleAt(root, p)).getFile();
      const copy = await read("assets/art/My_Skull.gif");
      const orig = await (await fetch("/assets/art/eye.gif")).blob();
      const a = loadGif(await copy.arrayBuffer()), b = loadGif(await orig.arrayBuffer());
      return {
        same: a.w === b.w && a.h === b.h && a.frames.length === b.frames.length
          && a.frames.every((f, i) => f.every((v, k) => v === b.frames[i][k])) && a.durations.join() === b.durations.join(),
        w: b.w,
        manifest: await (await read("assets/assets.toml")).text(),
        message: layout.message,
      };
    }""")
    assert saved["same"], "Save layout writes the art into assets/art/ with the same frames and durations"
    assert 'my_skull = "art/My_Skull.gif"' in saved["manifest"], "assets.toml names the copy"
    assert saved["message"].startswith("Saved") and "assets/art/My_Skull.gif" in saved["message"], (
        f"the status names the copy: {saved['message']}"
    )
    assert ed.js("(w) => { const f = layout.files['assets/art/My_Skull.gif']; return !f.blob && f.w === w; }", saved["w"]), (
        "after the save the editor reads the copy as a repo file"
    )

    # A file that is already in assets/ keeps its path: no second copy.
    ed.js("() => pickAt('assets/icons/eye_open.png')")
    page.click('#artList .asset[data-role="my_skull"] button:has-text("Choose...")')
    page.wait_for_function("() => entryOf('my_skull').path !== 'art/My_Skull.gif'")
    assert ed.js("() => entryOf('my_skull').path") == "icons/eye_open.png" and ed.js("() => newFiles().length") == 0, (
        "a file in assets/ is used where it is"
    )
    assert ed.dialogs == [], f"no dialogs {ed.dialogs}"
