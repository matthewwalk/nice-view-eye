#include <stdio.h>
#include <string.h>
#include <zephyr/kernel.h>
#include <dt-bindings/zmk/hid_usage_pages.h>
#include <dt-bindings/zmk/modifiers.h>
#include "keyname.h"
#include "../assets/custom_fonts.h"

#define MODS_CTRL (MOD_LCTL | MOD_RCTL)
#define MODS_SHIFT (MOD_LSFT | MOD_RSFT)
#define MODS_ALT (MOD_LALT | MOD_RALT)
#define MODS_GUI (MOD_LGUI | MOD_RGUI)

/* Keyboard page 0x1E-0x27 (digits) and 0x2D-0x38 (punctuation), without and with shift. */
static const char digits[] = "1234567890";
static const char digits_shifted[] = "!@#$%^&*()";
static const char punct[] = "-=[]\\#;'`,./";
static const char punct_shifted[] = "_+{}|~:\"~<>?";

static const char *keyboard_name(uint32_t id) {
    switch (id) {
    case 0x28: return "ENTER";
    case 0x29: return "ESC";
    case 0x2A: return "BSPC";
    case 0x2B: return "TAB";
    case 0x2C: return "SPACE";
    case 0x39: return "CAPS";
    case 0x46: return "PSCR";
    case 0x47: return "SCRLK";
    case 0x48: return "PAUSE";
    case 0x49: return "INS";
    case 0x4A: return "HOME";
    case 0x4B: return "PGUP";
    case 0x4C: return "DEL";
    case 0x4D: return "END";
    case 0x4E: return "PGDN";
    case 0x4F: return "RIGHT";
    case 0x50: return "LEFT";
    case 0x51: return "DOWN";
    case 0x52: return "UP";
    case 0x53: return "NUMLK";
    case 0x54: return "KP/";
    case 0x55: return "KP*";
    case 0x56: return "KP-";
    case 0x57: return "KP+";
    case 0x58: return "KPENT";
    case 0x63: return "KP.";
    case 0x65: return "MENU";
    case 0x7F: return "MUTE";
    case 0x80: return "VOL+";
    case 0x81: return "VOL-";
    case 0xE0:
    case 0xE4: return "CTRL";
    case 0xE1:
    case 0xE5: return "SHIFT";
    case 0xE2:
    case 0xE6: return "ALT";
    case 0xE3:
    case 0xE7: return "GUI";
    default: return NULL;
    }
}

static const char *consumer_name(uint32_t id) {
    switch (id) {
    case 0x6F: return "BRI+";
    case 0x70: return "BRI-";
    case 0xB5: return "NEXT";
    case 0xB6: return "PREV";
    case 0xB7: return "STOP";
    case 0xB8: return "EJECT";
    case 0xCD: return "PLAY";
    case 0xE2: return "MUTE";
    case 0xE9: return "VOL+";
    case 0xEA: return "VOL-";
    default: return NULL;
    }
}

/* Write the key without modifiers into base. Return true if shift is part of the label. */
static bool keyboard_base(char *base, size_t len, uint32_t id, uint8_t mods) {
    bool shift = mods & MODS_SHIFT;
    const char *name;

    if (id >= 0x04 && id <= 0x1D) {
        /* Letters: lowercase alone, uppercase with any modifier. */
        char c = (mods ? 'A' : 'a') + (id - 0x04);
        snprintf(base, len, "%c", c);
        return shift && (mods & ~MODS_SHIFT) == 0;
    }
    if (id >= 0x1E && id <= 0x27) {
        snprintf(base, len, "%c", (shift ? digits_shifted : digits)[id - 0x1E]);
        return shift;
    }
    if (id >= 0x2D && id <= 0x38) {
        snprintf(base, len, "%c", (shift ? punct_shifted : punct)[id - 0x2D]);
        return shift;
    }
    if (id >= 0x3A && id <= 0x45) {
        snprintf(base, len, "F%d", (int)(id - 0x3A + 1));
        return false;
    }
    if (id >= 0x68 && id <= 0x73) {
        snprintf(base, len, "F%d", (int)(id - 0x68 + 13));
        return false;
    }
    if (id >= 0x59 && id <= 0x62) {
        snprintf(base, len, "KP%c", digits[id - 0x59]);
        return false;
    }
    name = keyboard_name(id);
    if (name != NULL) {
        snprintf(base, len, "%s", name);
    } else {
        snprintf(base, len, "K%02X", (unsigned int)id);
    }
    return false;
}

void key_label_from_usage(char *buf, size_t len, uint16_t page, uint32_t id, uint8_t mods) {
    char base[KEY_LABEL_LEN] = {};
    bool shift_in_base = false;

    if (page == HID_USAGE_KEY && id >= 0xE0 && id <= 0xE7) {
        /* A modifier key alone: show its name only. */
        snprintf(buf, len, "%s", keyboard_name(id));
        return;
    }

    if (page == HID_USAGE_KEY) {
        shift_in_base = keyboard_base(base, sizeof(base), id, mods);
    } else if (page == HID_USAGE_CONSUMER) {
        const char *name = consumer_name(id);
        if (name != NULL) {
            snprintf(base, sizeof(base), "%s", name);
        } else {
            snprintf(base, sizeof(base), "C%03X", (unsigned int)id);
        }
    } else {
        snprintf(base, sizeof(base), "%X:%X", page, (unsigned int)id);
    }

    char prefix[6] = {};
    int n = 0;
    if (mods & MODS_CTRL) {
        prefix[n++] = 'C';
    }
    if (mods & MODS_ALT) {
        prefix[n++] = 'A';
    }
    if ((mods & MODS_SHIFT) && !shift_in_base) {
        prefix[n++] = 'S';
    }
    if (mods & MODS_GUI) {
        prefix[n++] = 'G';
    }

    if (n > 0) {
        snprintf(buf, len, "%s+%s", prefix, base);
    } else {
        snprintf(buf, len, "%s", base);
    }
}

void draw_key_status(lv_obj_t *canvas, const struct status_state *state) {
    lv_draw_line_dsc_t line_dsc;
    init_line_dsc(&line_dsc, LVGL_FOREGROUND, 1);

    /* A frame with cut corners, in the space where the gem had its WPM gauge. */
    const int top = 1;
    const int bottom = 19;
    lv_point_t frame[] = {
        {3, top},     {64, top},        {67, top + 3}, {67, bottom - 3}, {64, bottom},
        {3, bottom}, {0, bottom - 3}, {0, top + 3},  {3, top},
    };
    canvas_draw_line(canvas, frame, ARRAY_SIZE(frame), &line_dsc);

    lv_draw_label_dsc_t label_dsc;
    init_label_dsc(&label_dsc, LVGL_FOREGROUND, &pixel_operator_mono, LV_TEXT_ALIGN_CENTER);
    canvas_draw_text(canvas, 0, top + 3, 68, &label_dsc, state->key_label);
}
