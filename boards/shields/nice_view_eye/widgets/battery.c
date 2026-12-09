#include <stdio.h>
#include <zephyr/kernel.h>
#include "battery.h"
#include "widget.h"

#define BOLT_SPACE 7 /* px at the right of the box for the charging icon, as in gen_assets.py */

/* The level, right-aligned in the box. When the battery charges, the bolt is at
 * the right edge and the level moves to its left. */
static void draw_battery(lv_obj_t *canvas, int32_t w, int32_t h, const struct status_state *state) {
    lv_draw_label_dsc_t label_dsc;
    init_label_dsc(&label_dsc, LVGL_FOREGROUND, &screen_font, LV_TEXT_ALIGN_RIGHT);

    char text[10] = {};
    snprintf(text, sizeof(text), "%i%%", state->battery);

    if (!state->charging) {
        canvas_draw_text(canvas, 0, 0, w, &label_dsc, text);
        return;
    }

    lv_draw_image_dsc_t img_dsc;
    lv_draw_image_dsc_init(&img_dsc);
    canvas_draw_text(canvas, 0, 0, w - BOLT_SPACE, &label_dsc, text);
    canvas_draw_img(canvas, w - BOLT_SPACE + 1, 3, &battery_icon_charging, &img_dsc);
}

WIDGET_DEFINE(battery, draw_battery, STATE_BATTERY, 0);
