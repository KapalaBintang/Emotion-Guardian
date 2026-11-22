#pragma once
#include "../../config/config.h"
#include "display_base.h"
#include "oled_display.h"
#include "lcd_display.h"
#include "tft_display.h"

class DisplayFactory {
public:
    static DisplayBase* create() {
        if (Config::DISPLAY_TYPE == Config::DisplayType::TFT) {
            return new TFTDisplay(
                Config::SCREEN_TFT_WIDTH,
                Config::SCREEN_TFT_HEIGHT,
                Config::PIN_TFT_DC,
                Config::PIN_TFT_RES,
                Config::PIN_TFT_CS
            );
        } else if (Config::DISPLAY_TYPE == Config::DisplayType::LCD) {
            return new LCDDisplay(Config::LCD_COLS, Config::LCD_ROWS, Config::LCD_ADDR);
        } else {
            return new OLEDDisplay(Config::OLED_WIDTH, Config::OLED_HEIGHT, Config::OLED_ADDR);
        }
    }
};
