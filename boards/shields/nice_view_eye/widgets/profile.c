#include <zephyr/kernel.h>
#include "profile.h"

#include "../generated/assets.h"

#define PROFILE_COUNT 5
#define PROFILE_GAP 3   /* px between two eyes */
#define PROFILE_ROW 130 /* screen row of the eye centers */

/* bt_indicator_icon_enabled marks the active profile and
 * bt_indicator_icon_disabled the others (both the same size, see
 * assets/assets.toml). The row is centered and follows the icon size. */
void draw_profile_status(lv_obj_t *canvas, const struct status_state *state) {
    lv_draw_image_dsc_t img_dsc;
    lv_draw_image_dsc_init(&img_dsc);

    const int32_t w = bt_indicator_icon_enabled.header.w;
    const int32_t h = bt_indicator_icon_enabled.header.h;
    const int32_t spacing = w + PROFILE_GAP;
    const int32_t x = (CANVAS_SIZE - (PROFILE_COUNT - 1) * spacing - w) / 2;
    const int32_t y = PROFILE_ROW - h / 2 + BUFFER_OFFSET_BOTTOM;

    for (int i = 0; i < PROFILE_COUNT; i++) {
        const lv_img_dsc_t *icon = i == state->active_profile_index ? &bt_indicator_icon_enabled
                                                                     : &bt_indicator_icon_disabled;
        canvas_draw_img(canvas, x + i * spacing, y, icon, &img_dsc);
    }
}
