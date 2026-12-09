#include <stdio.h>
#include <zephyr/kernel.h>
#include "wpm.h"
#include "widget.h"

#define WPM_POINTS 10

/* The grid, and a line through the last WPM_POINTS values. The line uses the
 * full box: from x 0 to w - 1, and from y h - 2 up to y 1. With
 * CONFIG_NICE_VIEW_EYE_WPM_FIXED_RANGE the top is
 * CONFIG_NICE_VIEW_EYE_WPM_FIXED_RANGE_MAX, else the chart scales from the
 * lowest to the highest value. */
static void draw_wpm_chart(lv_obj_t *canvas, int32_t w, int32_t h,
                           const struct status_state *state) {
    lv_draw_image_dsc_t img_dsc;
    lv_draw_image_dsc_init(&img_dsc);
    canvas_draw_img(canvas, 0, 1, &wpm_grid, &img_dsc);

    const int32_t base = h - 2;
    const int32_t height = h - 3;
    int min = 0;
    int max;

#if IS_ENABLED(CONFIG_NICE_VIEW_EYE_WPM_FIXED_RANGE)
    max = CONFIG_NICE_VIEW_EYE_WPM_FIXED_RANGE_MAX > 0 ? CONFIG_NICE_VIEW_EYE_WPM_FIXED_RANGE_MAX
                                                       : 100;
#else
    max = 0;
    min = 256;
    for (int i = 0; i < WPM_POINTS; i++) {
        max = MAX(max, state->wpm[i]);
        min = MIN(min, state->wpm[i]);
    }
#endif
    const int range = MAX(max - min, 1);

    lv_point_t points[WPM_POINTS];
    for (int i = 0; i < WPM_POINTS; i++) {
        const int value = CLAMP(state->wpm[i], min, max);
        points[i].x = i * (w - 1) / (WPM_POINTS - 1);
        points[i].y = base - (value - min) * height / range;
    }

    lv_draw_line_dsc_t line_dsc;
    init_line_dsc(&line_dsc, LVGL_FOREGROUND, 2);
    canvas_draw_line(canvas, points, WPM_POINTS, &line_dsc);
}

/* The newest WPM value, right-aligned in the box. */
static void draw_wpm(lv_obj_t *canvas, int32_t w, int32_t h, const struct status_state *state) {
    lv_draw_label_dsc_t label_dsc;
    init_label_dsc(&label_dsc, LVGL_FOREGROUND, &screen_font, LV_TEXT_ALIGN_RIGHT);

    char text[6] = {};
    snprintf(text, sizeof(text), "%d", state->wpm[WPM_POINTS - 1]);
    canvas_draw_text(canvas, 0, 0, w, &label_dsc, text);
}

WIDGET_DEFINE(wpm_chart, draw_wpm_chart, STATE_WPM, 0);
WIDGET_DEFINE(wpm, draw_wpm, STATE_WPM, 0);
