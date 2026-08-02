#include "command_handler.h"
#include "../system/logger.h"
#include "../utils/json_parser.h"
#include "../config/config.h"
#include <functional>

static const char* TAG = "CmdHandler";

CommandHandler::CommandHandler(
    LEDDriver&     led,
    ServoDriver&   servo,
    OLEDDriver&    oled,
    SpeakerDriver& speaker,
    const char*    deviceId
) : _led(led), _servo(servo), _oled(oled), _speaker(speaker), _deviceId(deviceId) {}

void CommandHandler::setPublishCallback(PublishFn fn) {
    _publish = fn;
}

void CommandHandler::handle(const char* topic, const uint8_t* payload, unsigned int length) {
    // Null-terminate the payload
    char buf[length + 1];
    memcpy(buf, payload, length);
    buf[length] = '\0';

    LOG_INFO(TAG, String("Received on ") + topic + " → " + buf);

    JsonDocument doc;
    if (!JsonParser::parse(buf, doc)) {
        publishError("parse_error", "Failed to parse JSON payload");
        return;
    }

    const char* type = doc["type"] | "";

    bool success = false;

    if (strcmp(type, "led") == 0) {
        success = _led.execute(doc);
    } else if (strcmp(type, "servo") == 0) {
        success = _servo.execute(doc);
    } else if (strcmp(type, "oled") == 0) {
        success = _oled.execute(doc);
    } else if (strcmp(type, "speaker") == 0) {
        success = _speaker.execute(doc);
    } else {
        LOG_WARN(TAG, String("Unknown command type: ") + type);
        publishError("unknown_type", (String("No driver for type: ") + type).c_str());
        return;
    }

    publishAck(type, success);
}

void CommandHandler::publishAck(const char* commandType, bool success) {
    if (!_publish) return;
    JsonDocument doc;
    JsonParser::buildAck(doc, _deviceId, commandType, success);
    _publish(Config::TOPIC_EVENT, JsonParser::serialize(doc));
}

void CommandHandler::publishError(const char* code, const char* message) {
    LOG_ERROR(TAG, String("[") + code + "] " + message);
    if (!_publish) return;
    JsonDocument doc;
    JsonParser::buildError(doc, _deviceId, code, message);
    _publish(Config::TOPIC_ERROR, JsonParser::serialize(doc));
}
