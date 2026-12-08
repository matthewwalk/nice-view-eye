#include <zephyr/kernel.h>
#include "art.h"
#include "../generated/assets.h"

static void show_next_frame(lv_timer_t *timer) {
    static uint16_t frame;
    lv_obj_t *art = lv_timer_get_user_data(timer);

    frame = (frame + 1) % PERIPHERAL_ART_FRAME_COUNT;
    lv_img_set_src(art, peripheral_art_frames[frame]);
    // The new period starts now, so the frame stays for its own duration.
    lv_timer_set_period(timer, peripheral_art_durations[frame]);
}

void draw_art(lv_obj_t *parent) {
    lv_obj_t *art = lv_img_create(parent);
    lv_obj_align(art, LV_ALIGN_LEFT_MID, PERIPHERAL_ART_OFFSET_X, 0);
    lv_img_set_src(art, peripheral_art_frames[0]);

    if (IS_ENABLED(CONFIG_NICE_VIEW_ELDRITCH_ANIMATION) && PERIPHERAL_ART_FRAME_COUNT > 1) {
        lv_timer_create(show_next_frame, peripheral_art_durations[0], art);
    }
}
