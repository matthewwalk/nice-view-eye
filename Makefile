# Regenerate the generated sources and the docs/ previews.

.PHONY: assets format

# The fonts, icons and art in boards/shields/nice_view_eldritch/generated/,
# and docs/central.png and docs/peripheral.png. Run it after you change a
# file in assets/.
assets:
	uv run --with pillow tools/gen_assets.py

# Format the C sources (needs clang-format). Generated files stay as written.
format:
	find boards -name '*.[ch]' ! -path '*/generated/*' | xargs clang-format -i
