#include <zephyr/kernel.h>
#include "art.h"
#include "../assets/eldritch.h"

void draw_art(lv_obj_t *parent) {
    lv_obj_t *art = lv_img_create(parent);
    lv_obj_align(art, LV_ALIGN_LEFT_MID, ELDRITCH_OFFSET_X, 0);
    lv_img_set_src(art, &eldritch_art);
}
