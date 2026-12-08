# Regenerate the generated sources and the docs/ previews.

.PHONY: assets editor format

EDITOR_PORT ?= 8000
EDITOR_URL = http://127.0.0.1:$(EDITOR_PORT)/tools/pixel_editor.html

# The fonts, icons and art in boards/shields/nice_view_eldritch/generated/,
# and docs/central.png and docs/peripheral.png. Run it after you change a
# file in assets/.
assets:
	uv run --with pillow tools/gen_assets.py

# Serve the repo on this computer only and open the pixel editor. On
# localhost, Chrome and Edge can save back to the file that you opened.
# Stop it with Ctrl+C. Another port: make editor EDITOR_PORT=8080
editor:
	@echo "Pixel editor: $(EDITOR_URL)"
	@(sleep 1; python3 -m webbrowser -t "$(EDITOR_URL)" >/dev/null) &
	python3 -m http.server $(EDITOR_PORT) --bind 127.0.0.1 --directory .

# Format the C sources (needs clang-format). Generated files stay as written.
format:
	find boards -name '*.[ch]' ! -path '*/generated/*' | xargs clang-format -i
