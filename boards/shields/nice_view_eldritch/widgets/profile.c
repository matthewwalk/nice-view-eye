#include <zephyr/kernel.h>
#include "profile.h"

LV_IMG_DECLARE(eye_open);
LV_IMG_DECLARE(eye_closed);

#define PROFILE_COUNT 5
#define PROFILE_GAP 3   /* px between two eyes */
#define PROFILE_ROW 130 /* screen row of the eye centers */

/* The eyes come from art/bt_indicator_eye_*.png (both the same size). The row
 * is centered and follows the image size. */
void draw_profile_status(lv_obj_t *canvas, const struct status_state *state) {
    lv_draw_image_dsc_t img_dsc;
    lv_draw_image_dsc_init(&img_dsc);

    const int32_t w = eye_open.header.w;
    const int32_t h = eye_open.header.h;
    const int32_t spacing = w + PROFILE_GAP;
    const int32_t x = (CANVAS_SIZE - (PROFILE_COUNT - 1) * spacing - w) / 2;
    const int32_t y = PROFILE_ROW - h / 2 + BUFFER_OFFSET_BOTTOM;

    for (int i = 0; i < PROFILE_COUNT; i++) {
        const lv_img_dsc_t *eye = i == state->active_profile_index ? &eye_open : &eye_closed;
        canvas_draw_img(canvas, x + i * spacing, y, eye, &img_dsc);
    }
}
