#pragma once

/*
 * A widget draws one kind of live state (the battery level, the WPM chart)
 * into a box. assets/layout.toml gives the position and the size of each box,
 * and the generator writes them into generated/layout.c. A widget does not
 * know where its box is: it draws from (0, 0), the top left of the box, in
 * portrait, and stays inside w x h.
 *
 * To add a widget, write a draw function in a new file in widgets/ and give it
 * a name with WIDGET_DEFINE. Then put the name in assets/layout.toml.
 */

#include <lvgl.h>
#include <zephyr/kernel.h>
#include "util.h"
#include "../generated/assets.h"

/* The parts of struct status_state. A listener in screen.c sets one part, and
 * then the widgets that use that part draw again. */
enum status_part {
    STATE_BATTERY = BIT(0), /* battery, charging */
    STATE_OUTPUT = BIT(1),  /* selected_endpoint, the active profile, connected */
    STATE_LAYER = BIT(2),   /* layer_index, layer_label */
    STATE_WPM = BIT(3),     /* wpm */
    STATE_KEY = BIT(4),     /* key_label */
};

struct widget {
    /* Draw the state into canvas, a w x h portrait canvas that is filled with
     * the background color. Use the canvas_draw_* helpers of util.h. */
    void (*draw)(lv_obj_t *canvas, int32_t w, int32_t h, const struct status_state *state);
    /* The STATE_* parts that make the widget draw again. */
    uint32_t redraw_on;
    /* If more than 0, the widget also draws again at this interval in ms, for
     * an animation that the code makes (use lv_tick_get() for the time). */
    uint32_t period_ms;
};

/* Define the widget <name>_widget. The generator finds the name here, so put
 * the macro at the start of a line. */
#define WIDGET_DEFINE(name, draw_fn, redraw_parts, period)                                         \
    const struct widget name##_widget = {                                                          \
        .draw = draw_fn, .redraw_on = redraw_parts, .period_ms = period}

enum placement_kind {
    PLACEMENT_WIDGET,
    PLACEMENT_IMAGE,
    PLACEMENT_TEXT,
};

/* One line of assets/layout.toml. The box is in portrait px. */
struct placement {
    enum placement_kind kind;
    int16_t x, y, w, h;
    const struct widget *widget; /* PLACEMENT_WIDGET */
    const char *text;            /* PLACEMENT_TEXT */
    const lv_font_t *font;       /* PLACEMENT_TEXT */
    lv_text_align_t align;       /* PLACEMENT_TEXT */
    const struct art *art;       /* PLACEMENT_IMAGE */
    uint8_t *buf;                /* the landscape canvas buffer (h x w), not for images */
};

/* The placements of this split role, in the order of layout.toml. */
extern const struct placement layout[LAYOUT_COUNT];
