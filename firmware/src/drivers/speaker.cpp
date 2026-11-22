#include "speaker.h"
#include "../config/config.h"

bool Speaker::begin(HardwareSerial& serial, uint8_t volume) {
    // Explicitly configure RX and TX pins for ESP32 UART
    // ESP32 RX = GPIO 17 (from DFPlayer TX)
    // ESP32 TX = GPIO 16 (to DFPlayer RX)
    serial.begin(9600, SERIAL_8N1, Config::PIN_DFPLAYER_RX, Config::PIN_DFPLAYER_TX);
    
    // DFPlayer needs time to boot up SD card & internal DSP
    delay(1000);

    // Use isACK=false (one-way non-blocking mode) to ensure compatibility with clone DFPlayer chips
    // and avoid any blocking/hanging while waiting for ACK packets.
    bool ok = _player.begin(serial, /*isACK=*/false, /*doReset=*/false);

    if (!ok) {
        Serial.println("[ERROR] [Speaker] DFPlayer not detected — check wiring & SD card");
        _ready = false;
        return false;
    }

    _ready = true;
    delay(200);
    _player.outputDevice(DFPLAYER_DEVICE_SD);
    delay(200);
    _player.volume(volume);
    delay(100);

    Serial.println("[INFO] [Speaker] DFPlayer ready, volume=" + String(volume));
    return true;
}

void Speaker::play(uint8_t track) {
    if (!_ready) {
        Serial.println("[WARN] [Speaker] Not ready — cannot play track " + String(track));
        return;
    }
    Serial.println("[INFO] [Speaker] Playing track " + String(track));
    
    // Send both playMp3Folder and standard play to support both /mp3/0001.mp3 and root 0001.mp3
    _player.playMp3Folder(track);
    delay(50);
    _player.play(track);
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
