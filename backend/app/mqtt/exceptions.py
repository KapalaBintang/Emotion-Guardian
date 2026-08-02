class MQTTError(Exception):
    """Base exception for all MQTT-related errors."""
    pass


class MQTTConnectionError(MQTTError):
    """Raised when the client cannot connect to the MQTT broker."""
    pass


class MQTTPublishError(MQTTError):
    """Raised when publishing a message fails."""
    pass


class MQTTSubscribeError(MQTTError):
    """Raised when subscribing to a topic fails."""
    pass
