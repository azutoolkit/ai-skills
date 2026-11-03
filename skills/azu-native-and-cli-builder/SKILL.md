---
name: azu-native-and-cli-builder
description: Build native mobile and desktop backends, embedded single-binary desktop apps (Tauri/WebView + local Azu + CQL SQLite), and native Crystal CLIs or background daemons with the Azu Toolkit. Use when building iOS/Android/macOS/Windows/Linux backends, device-code or challenge-response native auth, local desktop sidecars, or CLI tools.
license: MIT
metadata:
  author: Azu Toolkit
  version: "1.0.0"
---

# Azu Native Mobile, Desktop & CLI Builder (`azu-native-and-cli-builder`)

## Overview

Use this skill to build three classes of **native applications** with the **Azu Toolkit**:

1. **Native Mobile & Desktop Backends (iOS, Android, macOS, Windows, Linux)**: Typed REST + WebSocket backends with OpenAPI 3.1 SDK generation and `Authly` native authentication (PKCE `S256` with custom URI schemes/Universal Links, RFC 8628 Device Code, Ed25519/ECDSA hardware key Challenge-Response, and Refresh Token rotation).
2. **Local Single-Binary Desktop Apps (Tauri / Native WebView + Embedded Azu + CQL SQLite)**: Embedding an Azu server bound to an ephemeral loopback port (`127.0.0.1:0`) with a local SQLite database inside OS application support directories.
3. **Native Crystal CLIs & Daemon Agents (`azu new --type cli`)**: Single-binary command-line tools and background worker daemons supporting both interactive TTY output and `--ui json` NDJSON agent envelopes.

---

## 1. Architecture A: Native Mobile & Desktop Backends

### 1.1 Native OAuth 2.0 & Cryptographic Auth Flows (`Authly`)

Native clients are **public clients** (cannot store static client secrets safely) or **hardware-key bound clients**:

| Native Platform | Recommended `Authly` Grant | Key Security Controls |
|-----------------|----------------------------|-----------------------|
| iOS / Android / Desktop GUI | Authorization Code + PKCE (`S256`) | `public_client = true`, `enforce_pkce = true`, `enforce_s256 = true`, Universal Links or custom URI scheme (`myapp://oauth/callback`) |
| Secure Enclave / Passkey / Biometric | Cryptographic Challenge-Response (`urn:authly:params:oauth:grant-type:challenge_response`) | Per-device Ed25519 or ECDSA-P256 public key registered on enrollment; signs short-lived challenge nonce |
| CLI / Headless / Apple TV / IoT | Device Authorization Grant (RFC 8628) | `POST /oauth/device_authorization` -> user enters `user_code` in browser -> CLI polls `POST /oauth/token` |
| Long-Lived Native Sessions | Refresh Token (`refresh_token`) | `rotate_refresh_tokens = true` with automatic replay family revocation (`revoke_family`) |

### 1.2 Generating Native Client SDKs from `Azu::OpenAPI`

Export the OpenAPI 3.1 contract so Swift, Kotlin, Dart/Flutter, or Rust clients are generated directly from Azu `Endpoint` and `Request`/`Response` structs:

```bash
# Export OpenAPI 3.1 JSON spec
azu openapi:export --output openapi/openapi.v1.json --ui json

# Example: Generate Swift or Kotlin client SDKs from openapi/openapi.v1.json
# openapi-generator-cli generate -i openapi/openapi.v1.json -g swift5 -o sdks/ios
# openapi-generator-cli generate -i openapi/openapi.v1.json -g kotlin -o sdks/android
```

---

## 2. Architecture B: Embedded Desktop Sidecar (Tauri / WebView + Azu + SQLite)

When building a local-first desktop app with Tauri or native `webview`, compile Azu as a self-contained native sidecar binary (`crystal build src/desktop_main.cr --release`):

1. **Store CQL SQLite data in the OS Application Support directory**:
   - macOS: `~/Library/Application Support/<AppName>/app.db`
   - Linux: `~/.local/share/<AppName>/app.db`
   - Windows: `%APPDATA%\<AppName>\app.db`
2. **Enable SQLite WAL mode and busy timeout** on boot (`PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; PRAGMA busy_timeout=5000;`).
3. **Bind Azu to `127.0.0.1:0` (ephemeral port)** and generate a per-launch random bearer token (`DESKTOP_IPC_TOKEN`) written to `stdout` as a single JSON handshake line so only the parent Tauri/WebView process can call the local server.
4. **Shut down cleanly** when `STDIN` closes (parent desktop window exited) or on `SIGINT`/`SIGTERM`.

---

## 3. Architecture C: Native Crystal CLIs & Daemon Agents (`--type cli`)

### 3.1 Scaffolding a Native CLI Project

```bash
azu new my_cli --type cli --yes --ui json
cd my_cli
```

### 3.2 Dual-Mode CLI Dispatch (`serve` vs `task:name` + `--ui json`)

Production Azu binaries often support both running the HTTP/worker server and executing operational CLI tasks in the same compiled binary (`bin/app`):

- Support `--ui json` (or `AZU_UI=json`) to emit structured NDJSON (`{"type":"result","status":"ok",...}`) for AI agents and CI pipelines.
- Support RFC 8628 Device Code login (`my_cli auth login`) storing credentials in OS keychain or `0600` `~/.config/<app>/credentials.json`.
- Use distinct exit codes (`0` = success, `1` = runtime error, `2` = usage/validation error, `3` = auth/permission failure).

---

## References

- **[references/native-auth-and-desktop-patterns.md](references/native-auth-and-desktop-patterns.md)** — Complete code templates for Tauri/WebView embedded Azu + SQLite sidecars, Ed25519 challenge-response enrollment & verification, RFC 8628 CLI device login, and dual-mode CLI/daemon entrypoints.
