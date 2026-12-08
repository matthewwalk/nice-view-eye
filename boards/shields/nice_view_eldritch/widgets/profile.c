#include <zephyr/kernel.h>
#include "profile.h"

LV_IMG_DECLARE(eye_open);
LV_IMG_DECLARE(eye_closed);

#define PROFILE_COUNT 5
#define EYE_W 11
#define EYE_H 7
#define PROFILE_SPACING 14
#define PROFILE_X ((CANVAS_SIZE - (PROFILE_COUNT - 1) * PROFILE_SPACING - EYE_W) / 2)
#define PROFILE_Y (130 - EYE_H / 2) /* centered on screen row 130 */

void draw_profile_status(lv_obj_t *canvas, const struct status_state *state) {
    lv_draw_image_dsc_t img_dsc;
    lv_draw_image_dsc_init(&img_dsc);

    for (int i = 0; i < PROFILE_COUNT; i++) {
        const lv_img_dsc_t *eye = i == state->active_profile_index ? &eye_open : &eye_closed;
        canvas_draw_img(canvas, PROFILE_X + i * PROFILE_SPACING, PROFILE_Y + BUFFER_OFFSET_BOTTOM, eye,
                        &img_dsc);
    }
}
