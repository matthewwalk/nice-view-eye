# Regenerate the generated sources and the docs/ previews.

.PHONY: art font format

# The peripheral art, the profile eyes, and docs/central.png and
# docs/peripheral.png. Run it after you change a file in art/.
art:
	uv run --with pillow tools/gen_art.py

# The gothic font from art/font.png, then the art and the previews.
font:
	uv run --with pillow tools/gen_font.py
	uv run --with pillow tools/gen_art.py

# Format the C sources (needs clang-format).
format:
	find boards -name '*.[ch]' ! -name pixel_operator_mono.c ! -name gothic_lower.c | xargs clang-format -i
