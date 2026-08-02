#pragma once
#include <Arduino.h>
#include <ArduinoJson.h>
#include "../devices/led.h"
#include "../devices/servo.h"
#include "../devices/oled.h"
#include "../devices/speaker.h"

// ============================================================
//  CommandHandler — parses raw MQTT payloads and dispatches
//  to the appropriate device driver.
//
//  The MQTT client calls handle() for every incoming message.
//  CommandHandler is the ONLY place that inspects the "type" field.
// ============================================================

// Callback type for publishing ACK / error events back to MQTT
using PublishFn = std::function<void(const char* topic, const String& payload)>;

class CommandHandler {
public:
    CommandHandler(
        LEDDriver&     led,
        ServoDriver&   servo,
        OLEDDriver&    oled,
        SpeakerDriver& speaker,
        const char*    deviceId
    );

    void setPublishCallback(PublishFn fn);

    // Called by MQTTClient for every received message.
    void handle(const char* topic, const uint8_t* payload, unsigned int length);

private:
    LEDDriver&     _led;
    ServoDriver&   _servo;
    OLEDDriver&    _oled;
    SpeakerDriver& _speaker;
    const char*    _deviceId;
    PublishFn      _publish;

    void publishAck(const char* commandType, bool success);
    void publishError(const char* code, const char* message);
};
