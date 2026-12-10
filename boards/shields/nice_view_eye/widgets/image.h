#pragma once

#include <lvgl.h>
#include "widget.h"

/* Show the art of an image box. An art with more than one
 * frame plays if CONFIG_NICE_VIEW_EYE_ANIMATION is enabled. */
void image_create(lv_obj_t *parent, const struct box *p);
