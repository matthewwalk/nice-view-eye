#include <stdio.h>
#include <string.h>
#include <zephyr/kernel.h>
#include "layer.h"
#include "widget.h"

/* The name of the highest active layer in lowercase, centered in the box. A
 * layer with no name shows its number. */
static void draw_layer(lv_obj_t *canvas, int32_t w, int32_t h, const struct status_state *state) {
    lv_draw_label_dsc_t label_dsc;
    init_label_dsc(&label_dsc, LVGL_FOREGROUND, &screen_font, LV_TEXT_ALIGN_CENTER);

    char text[10] = {};

    if (state->layer_label == NULL) {
        snprintf(text, sizeof(text), "layer %i", state->layer_index);
    } else {
        strncpy(text, state->layer_label, sizeof(text) - 1);
        to_lowercase(text);
    }

    canvas_draw_text(canvas, 0, 0, w, &label_dsc, text);
}

WIDGET_DEFINE(layer, draw_layer, STATE_LAYER, 0);
