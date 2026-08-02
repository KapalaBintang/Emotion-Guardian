from enum import Enum


class MQTTTopic(str, Enum):
    """
    Central registry for all MQTT topics.
    Prevents hardcoding topic strings across the codebase.
    """

    # Device -> Backend (Events/Subscribing)
    DEVICE_STATUS = "guardian/device/status"
    DEVICE_EVENTS = "guardian/device/events"
    DEVICE_LOGS = "guardian/device/log"
    DEVICE_HEARTBEAT = "guardian/device/heartbeat"

    # Backend -> Device (Commands/Publishing)
    CMD_LED = "guardian/led"
    CMD_SERVO = "guardian/servo"
    CMD_OLED = "guardian/oled"
    CMD_AUDIO = "guardian/audio"
    CMD_SYSTEM = "guardian/system"
