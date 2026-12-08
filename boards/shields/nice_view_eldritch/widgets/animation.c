#include <stdlib.h>
#include <zephyr/kernel.h>
#include "animation.h"
#include "../assets/eldritch.h"

void draw_animation(lv_obj_t *canvas) {
#if IS_ENABLED(CONFIG_NICE_VIEW_ELDRITCH_ANIMATION)
    lv_obj_t *art = lv_animimg_create(canvas);
    lv_obj_align(art, LV_ALIGN_LEFT_MID, ELDRITCH_OFFSET_X, 0);

    lv_animimg_set_src(art, (const void **)eldritch_frames, ELDRITCH_FRAME_COUNT);
    lv_animimg_set_duration(art, CONFIG_NICE_VIEW_ELDRITCH_ANIMATION_MS);
    lv_animimg_set_repeat_count(art, LV_ANIM_REPEAT_INFINITE);
    lv_animimg_start(art);
#else
    lv_obj_t *art = lv_img_create(canvas);
    lv_obj_align(art, LV_ALIGN_LEFT_MID, ELDRITCH_OFFSET_X, 0);

    lv_img_set_src(art, eldritch_frames[0]);
#endif
}
