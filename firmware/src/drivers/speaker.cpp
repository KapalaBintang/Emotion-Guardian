#include "speaker.h"
#include "../config/config.h"

bool Speaker::begin(HardwareSerial& serial, uint8_t volume) {
    serial.begin(9600);
    // DFPlayer needs time to initialise — blocking only during setup()
    uint32_t wait = millis() + Config::DFPLAYER_INIT_WAIT_MS;
    while (millis() < wait) { yield(); }

    if (!_player.begin(serial)) {
        Serial.println("[ERROR] [Speaker] DFPlayer not detected — check wiring & SD card");
        _ready = false;
        return false;
    }

    _player.volume(volume);
    _ready = true;
    Serial.println("[INFO] [Speaker] DFPlayer ready, volume=" + String(volume));
    return true;
}

void Speaker::play(uint8_t track) {
    if (!_ready) {
        Serial.println("[WARN] [Speaker] Not ready — cannot play track " + String(track));
        return;
    }
    _player.play(track);
    Serial.println("[INFO] [Speaker] Playing track " + String(track));
}

void Speaker::stop() {
    if (!_ready) return;
    _player.stop();
}

bool Speaker::isBusy() {
    if (!_ready) return false;
    // DFPlayer reports state: 512 = idle, 513 = playing, 514 = paused
    return (_player.readState() != 512);
}

void Speaker::setVolume(uint8_t vol) {
    if (!_ready) return;
    _player.volume(constrain(vol, 0, 30));
}
