# Regenerate the generated sources and the docs/ previews, serve the pixel
# editor, and format the C code. Run `make` alone for the list of targets.

.PHONY: help assets editor format
.DEFAULT_GOAL := help

EDITOR_PORT ?= 8000
# uv pins the tools: the generator's lockfile, and this clang-format.
CLANG_FORMAT = uvx clang-format@23.1.5
EDITOR_URL = http://127.0.0.1:$(EDITOR_PORT)/tools/pixel_editor.html

# The text after `##` on a target line is its help.
help: ## Show this list
	@awk -F ':.*## ' '/^[a-z][a-z-]*:.*## / { printf "  make %-8s %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

# The fonts, icons and art in boards/shields/nice_view_eye/generated/,
# and docs/central.png and docs/peripheral.png.
assets: ## Generate the C assets and the docs/ previews from assets/
	uv run --locked tools/gen_assets.py

# On localhost, Chrome and Edge can save back to the file that you opened.
editor: ## Serve the repo on 127.0.0.1 and open the pixel editor (EDITOR_PORT=8000)
	@echo "Pixel editor: $(EDITOR_URL)"
	@echo "Stop it with Ctrl+C."
	@(sleep 1; python3 -m webbrowser -t "$(EDITOR_URL)" >/dev/null) &
	python3 -m http.server $(EDITOR_PORT) --bind 127.0.0.1 --directory .

# Generated files stay as written.
format: ## Format the C sources with clang-format
	find boards -name '*.[ch]' ! -path '*/generated/*' | xargs $(CLANG_FORMAT) -i
