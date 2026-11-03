# JoobQ Core: Jobs, Queues, Encryption, Atomic Lua Scripts & Graceful Drain

## 1. Defining a Typed `JoobQ::Job` with Encryption & Secret Scrubbing

```crystal
require "joobq"

struct SendEmailJob
  include JoobQ::Job

  @queue   = "mailers"
  @retries = 3
  @expires = 1.day.total_seconds.to_i

  property recipient : String
  property subject : String

  # Encrypted at rest in Redis with AES-256-GCM (multi-key rotation via payload_keys):
  @[JoobQ::Encrypted]
  property body : JoobQ::EncryptedField(String)

  # Scrubbed automatically from error messages, backtraces, and Dead Letter Queue payloads:
  @[JoobQ::Secret]
  property smtp_token : String = ""

  def initialize(@recipient : String, @subject : String, body : String, @smtp_token : String = "")
    @body = JoobQ::EncryptedField(String).new(body)
  end

  def perform
    EmailService.deliver(to: @recipient, subject: @subject, html: @body.value)
  end
end
```

### Job Statuses & Auto-Registration
- Statuses: `Enqueued`, `Running`, `Completed`, `Retrying`, `Dead`, `Scheduled`, `Expired`.
- Every `JoobQ::Job` struct auto-registers with `QueueFactory` via `macro finalized` for dynamic instantiation and JSON Schema generation (`SendEmailJob.json_schema`).
- Alternatively, `encrypted_property body : String` provides transparent getter/setter wrapping over `EncryptedField(T)`.

---

## 2. Queues, Workers, `InFlight` & Graceful Drain

```crystal
JoobQ.configure do
  queue "mailers", 10, SendEmailJob, throttle: { limit: 100, period: 1.minute }
end
```

- **Adaptive Batch Claiming & `InFlight`**:
  Workers claim jobs from `<queue>` into `joobq:processing:<queue>`, track every claimed job in `InFlight`, and execute the middleware pipeline (`Throttle` -> `Retry` -> `Timeout`).
- **Atomic Redis Lua Scripts**:
  State transitions (`REQUEUE`, `PROMOTE_DUE`, `DeadLetterQueue::ADD/REMOVE/REDRIVE`) run as single-round-trip Lua scripts so jobs are never lost or duplicated across crashes.
- **Graceful Shutdown (`Lifecycle.stop!(timeout)`)**:
  Stops claiming new jobs, waits up to `timeout` for active jobs to finish, and calls `InFlight.reclaim_unsettled!` to atomically return any unfinished jobs from `joobq:processing:<queue>` back to `<queue>`.
