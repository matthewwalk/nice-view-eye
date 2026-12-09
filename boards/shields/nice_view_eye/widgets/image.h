#pragma once

#include <lvgl.h>
#include "widget.h"

/* Show the art of an image placement in its box. An art with more than one
 * frame plays if CONFIG_NICE_VIEW_EYE_ANIMATION is on. */
void image_create(lv_obj_t *parent, const struct placement *p);
