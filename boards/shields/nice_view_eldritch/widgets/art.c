#include <zephyr/kernel.h>
#include "art.h"
#include "../generated/assets.h"

void draw_art(lv_obj_t *parent) {
    lv_obj_t *art = lv_img_create(parent);
    lv_obj_align(art, LV_ALIGN_LEFT_MID, PERIPHERAL_ART_OFFSET_X, 0);
    lv_img_set_src(art, &peripheral_art);
}
