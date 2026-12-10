#include <zephyr/kernel.h>
#include "widget.h"

#define PROFILE_COUNT 5
#define PROFILE_GAP 3 /* px between two eyes, as in tools/gen_assets.py */

/* One icon for each Bluetooth profile, in a row centered in the box:
 * profile_icon_active for the active profile and
 * profile_icon_inactive for the others (both the same size, see
 * assets/assets.toml). */
static void draw_profiles(lv_obj_t *canvas, int32_t w, int32_t h,
                          const struct status_state *state) {
    lv_draw_image_dsc_t img_dsc;
    lv_draw_image_dsc_init(&img_dsc);

    const int32_t icon_w = profile_icon_active.header.w;
    const int32_t icon_h = profile_icon_active.header.h;
    const int32_t spacing = icon_w + PROFILE_GAP;
    const int32_t x = (w - (PROFILE_COUNT - 1) * spacing - icon_w) / 2;
    const int32_t y = (h - icon_h) / 2;

    for (int i = 0; i < PROFILE_COUNT; i++) {
        const lv_img_dsc_t *icon =
            i == state->active_profile_index ? &profile_icon_active : &profile_icon_inactive;
        canvas_draw_img(canvas, x + i * spacing, y, icon, &img_dsc);
    }
}

WIDGET_DEFINE(profiles, draw_profiles, STATE_OUTPUT, 0);
