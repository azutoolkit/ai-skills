# Session Storage Backends, Cryptography & Resilience Reference

## 1. Storage Backends (`Session::Store(T)`)

| Backend | Persistence | Key Features |
| :--- | :--- | :--- |
| `CookieStore(T)` | Client cookies (`_session` + `_session._data_`) | Encrypted + HMAC-SHA256 signed, 4096-byte max guard (`CookieSizeExceededException`) |
| `MemoryStore(T)` | Process memory (`Hash`) | Fast in-memory storage with `QueryableStore(T)` for specs and local development |
| `RedisStore(T)` | Redis `SETEX` (`session:<id>`) | Gzip `Compression` (`threshold: 256`), `CircuitBreaker`, exponential-backoff `Retry`, cursor-based `SCAN` (`QueryableStore(T)`), optional `encrypt_redis_data = true` |
| `ClusteredRedisStore(T)` | L1 in-memory LRU `LocalCache(T)` + L2 `RedisStore(T)` | Publishes session updates/deletions over Redis Pub/Sub (`ClusterCoordinator(T)`) so multi-node deployments evict stale L1 cache entries immediately |

---

## 2. Encryption, Signing & Client Binding

- **Encrypt-then-Sign (`Message::Encryptor` & `Message::Verifier`)**:
  - Encrypts payload with `AES-256-CBC` (random 16-byte IV appended to ciphertext).
  - Signs with `HMAC-SHA256` and verifies signature in constant time (`Crypto::Subtle.constant_time_compare`) before attempting decryption.
  - Supports PBKDF2-HMAC-SHA256 key derivation (`config.use_kdf = true`, configurable `kdf_iterations`).
  - Raises `Session::InsecureSecretException` at boot in `production`/`staging` if `SESSION_SECRET` is missing or shorter than 32 bytes.
- **Client Binding (`config.bind_to_ip`, `config.bind_to_user_agent`)**:
  Optionally binds sessions to client IP address and/or `User-Agent` fingerprint to detect session hijacking.

---

## 3. Fiber Isolation, Lifecycle & Azu Integration

- `Session::Store(T)` stores active sessions per fiber (`@current_sessions[Fiber.current]`) and cleans them up in `ensure`.
- Regenerate the session ID on privilege elevation (sign-in, MFA verification, role change) via `Session.session.regenerate_id` to prevent session fixation.
- When used with `Azu`, `Azu::SessionAdapter` bridges `Session.session` into templates, `Azu::Handler::CSRF`, and `Azu::Testing::Client`.
