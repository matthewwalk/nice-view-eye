#include <zephyr/kernel.h>
#include <zephyr/sys/util.h>
#include "widget.h"

/* The px between the parts, as in tools/gen_assets.py. */
#define SKULL_COLUMN_GAP 1    /* between the skulls of two neighbor profiles */
#define SKULL_ROW_GAP 2       /* between the top row and the bottom row */
#define SKULL_NUMBER_GAP 2    /* between the bottom row and the numbers */
#define SKULL_INDICATOR_GAP 1 /* between the numbers and the indicator */

#define PROFILE_COUNT 5

static const lv_img_dsc_t *const numbers[PROFILE_COUNT] = {
    &profile_number_1, &profile_number_2, &profile_number_3, &profile_number_4, &profile_number_5,
};

/* Draw icon centered on the column whose center is at cx. */
static void draw_centered(lv_obj_t *canvas, int32_t cx, int32_t y, const lv_img_dsc_t *icon,
                          lv_draw_image_dsc_t *img_dsc) {
    canvas_draw_img(canvas, cx - icon->header.w / 2, y, icon, img_dsc);
}

/* One column for each Bluetooth profile, in a zig-zag: the skulls of
 * profiles 1, 3 and 5 are in the bottom row, and those of profiles 2 and 4
 * in the top row. Below each column is its number (profile_number_N), and
 * below the number of the active profile is profile_indicator. The active
 * profile has skull_icon_active (the skull with crossed bones), the others
 * skull_icon_inactive. A skull icon is centered on its column and sits on
 * the bottom line of its row, so the bones can go above and to the sides
 * of the skull. The group is centered in the box. */
static void draw_profiles_skulls(lv_obj_t *canvas, int32_t w, int32_t h,
                                 const struct status_state *state) {
    lv_draw_image_dsc_t img_dsc;
    lv_draw_image_dsc_init(&img_dsc);

    const lv_img_dsc_t *on = &skull_icon_active;
    const lv_img_dsc_t *off = &skull_icon_inactive;
    const lv_img_dsc_t *indicator = &profile_indicator;

    int32_t widest = MAX(MAX(on->header.w, off->header.w), indicator->header.w);
    int32_t number_h = 0;
    for (int i = 0; i < PROFILE_COUNT; i++) {
        widest = MAX(widest, numbers[i]->header.w);
        number_h = MAX(number_h, numbers[i]->header.h);
    }
    const int32_t row_h = MAX(on->header.h, off->header.h);
    const int32_t step = off->header.w + SKULL_COLUMN_GAP;

    const int32_t group_w = (PROFILE_COUNT - 1) * step + widest;
    const int32_t group_h = 2 * row_h + SKULL_ROW_GAP + SKULL_NUMBER_GAP + number_h +
                            SKULL_INDICATOR_GAP + indicator->header.h;
    const int32_t x = (w - group_w) / 2 + widest / 2;
    const int32_t top_row_y = (h - group_h) / 2;
    const int32_t bottom_row_y = top_row_y + row_h + SKULL_ROW_GAP;
    const int32_t number_y = bottom_row_y + row_h + SKULL_NUMBER_GAP;
    const int32_t indicator_y = number_y + number_h + SKULL_INDICATOR_GAP;

    for (int i = 0; i < PROFILE_COUNT; i++) {
        const int32_t cx = x + i * step;
        const bool active = i == state->active_profile_index;
        const lv_img_dsc_t *skull = active ? on : off;
        const int32_t row_y = i % 2 == 0 ? bottom_row_y : top_row_y;

        draw_centered(canvas, cx, row_y + row_h - skull->header.h, skull, &img_dsc);
        draw_centered(canvas, cx, number_y, numbers[i], &img_dsc);
        if (active) {
            draw_centered(canvas, cx, indicator_y, indicator, &img_dsc);
        }
    }
}

WIDGET_DEFINE(profiles_skulls, draw_profiles_skulls, STATE_OUTPUT, 0);
