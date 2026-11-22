#pragma once
#include <Arduino.h>

class DisplayBase {
public:
    virtual ~DisplayBase() = default;

    virtual bool begin() = 0;
    virtual bool isReady() const = 0;

    virtual void showBoot() = 0;
    virtual void showStatus(const String& status) = 0;
    virtual void showStatus(const char* status) = 0;
    virtual void clear() = 0;
    virtual void showTestResult(const String& component, bool ok) = 0;
    virtual void showMessage(const String& line1, const String& line2 = "") = 0;
    virtual void showAction(const String& emotion, int level, const String& message) = 0;
    virtual void loop() = 0;
};
