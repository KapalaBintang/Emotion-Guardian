#include "speaker.h"
#include "../system/logger.h"

static const char* TAG = "Speaker";

void SpeakerDriver::begin() {
    // DFPlayer UART init deferred to Sprint 16
    LOG_INFO(TAG, "Stub initialised (Sprint 16 for DFPlayer)");
}

bool SpeakerDriver::execute(const JsonDocument& doc) {
    const char* action = doc["action"] | "unknown";
    const char* text   = doc["payload"] | doc["text"] | "";
    LOG_INFO(TAG, String("[STUB] action=") + action + " text=" + text + " — deferred to Sprint 16");
    return false;
}
