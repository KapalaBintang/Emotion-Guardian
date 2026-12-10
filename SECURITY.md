# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in Emotion Guardian, please **do not** open a public GitHub issue.

Instead, please report it privately using one of the following methods:
1. **GitHub Security Advisories** (preferred): Navigate to the repository's **Security** tab → **Advisories** → **Report a vulnerability**.
2. If private advisories are unavailable, open a minimal issue asking for a private contact channel without disclosing exploit details.

Please include:
- A clear description of the vulnerability and affected component (`backend`, `frontend`, `firmware`, or `docker`/`mosquitto`).
- Steps to reproduce or a proof-of-concept.
- Any suggested mitigation if you have one.

We aim to acknowledge reports within 72 hours and provide a fix or mitigation plan as quickly as possible.

## Security Considerations for Self-Hosting

Emotion Guardian is currently designed for **local/personal network deployment** and is not hardened for direct exposure to the public internet:

- **API Authentication**: The FastAPI endpoints do not yet enforce JWT or API-key authentication. Bind to `localhost` or a trusted private LAN, or place behind an authenticated reverse proxy.
- **MQTT Broker**: The default `mosquitto/config/mosquitto.conf` enables `allow_anonymous true` without TLS for local convenience. Before deploying on a shared network, enable username/password authentication (`mosquitto_passwd`) and TLS.
- **Secrets Management**:
  - Never commit `.env`, `.env.docker`, or `firmware/src/config/secrets.h`.
  - Keep `OPENROUTER_API_KEY`, database credentials, WiFi credentials, and MQTT credentials strictly in local ignored files or a secret manager.
- **Voice Data**: Recorded audio is stored in a temporary file during processing and deleted in a `finally` block; only transcripts and emotion scores are persisted in PostgreSQL. Treat the database as sensitive personal data.
