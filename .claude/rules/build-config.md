---
paths:
  - "boards/shields/nice_view_themes/Kconfig.*"
  - "boards/shields/nice_view_themes/*.conf"
  - "boards/shields/nice_view_themes/*.overlay"
  - "boards/shields/nice_view_themes/*.zmk.yml"
  - "boards/shields/nice_view_themes/CMakeLists.txt"
  - "zephyr/module.yml"
---

# Build configuration (Kconfig, devicetree, CMake)

- Compare with the upstream shield before you change these files:
  `gh api repos/zmkfirmware/zmk/contents/app/boards/shields/nice_view/<file>`.
  The overlay, the LVGL defaults in `Kconfig.defconfig` and the `.conf` come
  from it. Keep them the same unless the change needs them to differ.
- A new user option goes in `Kconfig.defconfig` inside
  `if SHIELD_NICE_VIEW_THEMES`, with a `NICE_VIEW_THEMES_` prefix. Add
  each new option to the Configuration table in `README.md`.
- `NICE_VIEW_WIDGET_STATUS` and `NICE_VIEW_WIDGET_INVERTED` have the same
  names as in the upstream nice!view shield. Do not rename them, because user
  configs set them.
- The display buffer and memory pool sizes (`LV_Z_VDB_SIZE`,
  `LV_Z_MEM_POOL_SIZE`, the dedicated thread stack size) have the upstream
  values. If a new widget makes the display thread fail or show nothing,
  examine these sizes first.
- The shield id `nice_view_themes` is in `Kconfig.shield`, the
  `*.zmk.yml` file and the file names. Users put it in `build.yaml`. Do not
  rename it.
- `zephyr/module.yml` must keep `board_root: .`. Without it, Zephyr does not
  find the shield.
- `NICE_VIEW_THEMES_THEME` (a string) names a theme, a file
  `themes/<theme>.toml`. `CMakeLists.txt` compiles `src/*.c`, the C file of
  each widget folder (`widgets/*/*.c`), `generated/*.c` (the assets of all
  themes) and `generated/<theme>/*.c` (the layout of the theme). It adds
  `src/`, `generated/` and `generated/<theme>/` to the include path, and
  stops with the list of the themes if `generated/<theme>/layout.h` does not
  exist. The linker removes the widgets and the assets that the layout does
  not use. The generator reads the default of the option for
  `docs/themes.json`: keep it as one `default "<theme>"` line.
