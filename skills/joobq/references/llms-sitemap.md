# JoobQ

## JoobQ & JoobQ Pro

- [Introduction](https://docs.joobq.io/readme.md): Background jobs and durable workflows for Crystal applications.
- [Compatibility and feature availability](https://docs.joobq.io/readme/compatibility.md): Choose a reproducible Core or Pro dependency graph before copying examples.
- [Adding Pro](https://docs.joobq.io/readme/adding-pro.md): Install once, configure the features you need, and retain a clear upgrade boundary.
- [Quick Start](https://docs.joobq.io/quick-start.md): Run a typed order-processing job with Crystal and Redis.
- [Use JoobQ in an Azu application](https://docs.joobq.io/quick-start/azu-application.md): Generate jobs and inspect the same application configuration from the CLI.
- [Your first Pro workflow](https://docs.joobq.io/quick-start/first-workflow.md): Run one order-processing activity through the Pro workflow engine.
- [Guides](https://docs.joobq.io/guides.md): Practical walkthroughs for building, testing, and recovering background work.
- [Jobs](https://docs.joobq.io/guides/jobs.md): Write a typed job, admit work, and keep retries safe.
- [Queues](https://docs.joobq.io/guides/queues.md): Connect a concrete job type to the right queue and execution capacity.
- [Scheduling](https://docs.joobq.io/guides/scheduling.md): Choose delayed admission, a local recurring callback, or a durable Pro schedule.
- [Configuration](https://docs.joobq.io/guides/configuration.md): Give producers, workers, and inspection tools one predictable boot configuration.
- [Workers](https://docs.joobq.io/guides/workers.md): Start the correct runtime, check progress, and stop it deliberately.
- [Clients and producers](https://docs.joobq.io/guides/clients.md): Admit jobs and interact with workflow runs without starting another worker.
- [Workflows](https://docs.joobq.io/guides/workflows.md): Build a typed workflow, start a run, and follow its result through the existing engine.
- [Wait for approval](https://docs.joobq.io/guides/wait-for-approval.md): Pause a workflow for an external decision without holding an activity open.
- [Handle failures](https://docs.joobq.io/guides/handle-failures.md): Choose retries, compensation, and replay based on what actually happened.
- [Test workflows](https://docs.joobq.io/guides/test-workflows.md): Test business behavior, graph structure, and real worker execution separately.
- [Design Patterns](https://docs.joobq.io/design-patterns.md): Choose a small, repeatable structure for the work your application needs.
- [Thin jobs](https://docs.joobq.io/design-patterns/thin-jobs.md): Keep a job small so its business operation is easy to test and reuse.
- [Fan-out and join](https://docs.joobq.io/design-patterns/fan-out-and-join.md): Run independent workflow branches together and join them before continuing.
- [Sagas and compensation](https://docs.joobq.io/design-patterns/sagas.md): Recover from a later failure with explicit compensating operations.
- [Transactional outbox](https://docs.joobq.io/design-patterns/transactional-outbox.md): Bridge a database transaction and Redis admission without hiding the crash window.
- [Production Deployment](https://docs.joobq.io/production-deployment.md): Build a deployment around workers, Redis durability, and measurable recovery goals.
- [Deploy workers](https://docs.joobq.io/production-deployment/deploy-workers.md): Run a separate worker service with explicit startup and shutdown ownership.
- [Redis and recovery](https://docs.joobq.io/production-deployment/redis-and-recovery.md): Protect queue history and prove that a backup can restore useful work.
- [Operate and upgrade](https://docs.joobq.io/production-deployment/operate-and-upgrade.md): Monitor completed work and deploy changes without abandoning old runs.
- [JoobQ Cloud](https://docs.joobq.io/joobq-cloud.md): Run JoobQ workers and Redis on the cloud infrastructure you choose.
- [Prepare your application](https://docs.joobq.io/joobq-cloud/prepare-your-application.md): Prepare a versioned worker artifact, runtime configuration, and cloud connection budget.
- [Deploy on Kubernetes](https://docs.joobq.io/joobq-cloud/kubernetes.md): Deploy a tested worker image with private Redis access and enough time to stop.
- [Core Concepts](https://docs.joobq.io/core.md): Understand what a job becomes between enqueueing and completion.
- [Queues and workers](https://docs.joobq.io/core/queues-workers.md): Register the queue you intend to consume and size capacity deliberately.
- [Retries and dead letters](https://docs.joobq.io/core/retries-dlq.md): Recover transient failures without turning replay into duplicate side effects.
- [Scheduling](https://docs.joobq.io/core/scheduling.md): Separate a future job from recurring scheduling and durable workflow schedules.
- [Delivery — Preview](https://docs.joobq.io/core/delivery.md): Use explicit admission, leased claims, and receipts without confusing them with legacy queues.
- [Pro Features](https://docs.joobq.io/pro.md): Add coordination and visibility without replacing the concepts you already know.
- [Workflows and activity execution](https://docs.joobq.io/pro/workflows.md): Coordinate dependent work through a persisted history and explicit recovery rules.
- [Workflow DSL — Preview](https://docs.joobq.io/pro/workflow-dsl.md): Build durable workflows with sequential steps and explicit parallel branches.
- [DSL reference](https://docs.joobq.io/pro/workflow-dsl/reference.md): The complete preview authoring surface, with explicit ordering and data references.
- [Lifecycle controls](https://docs.joobq.io/pro/workflow-dsl/lifecycle.md): Use existing lifecycle capabilities through declarative Crystal helpers.
- [Migration guide](https://docs.joobq.io/pro/workflow-dsl/migration.md): Adopt the DSL without silently changing persisted identities or dependency graphs.
- [Distributed coordination](https://docs.joobq.io/pro/coordination.md): Choose batching, uniqueness, and rate limiting for the guarantee you actually need.
- [Metrics, percentiles, alerts, and logs](https://docs.joobq.io/pro/observability.md): Know what each metric measures before using it to make an operational decision.
- [CLI and terminal management](https://docs.joobq.io/pro/management.md): Inspect Core and Pro through the same command center.
- [Configuration](https://docs.joobq.io/configuration.md): Keep queue definitions, environment settings, and deployment secrets separate.
- [Redis connections and resilience](https://docs.joobq.io/configuration/redis.md): Connect every producer and worker to the same verified Redis service.
- [Concurrency and shutdown](https://docs.joobq.io/configuration/concurrency.md): Tune work in flight without confusing fibers, threads, and connection counts.
- [Management access and Pro credentials](https://docs.joobq.io/configuration/access.md): Separate operational authorization from dependency access and licensing.
- [Best Practices](https://docs.joobq.io/best-practices.md): Make repeated work safe, failures visible, and recovery routine.
- [Write idempotent jobs](https://docs.joobq.io/best-practices/idempotency.md): Retries should repeat the attempt without repeating the business effect.
- [Application architecture](https://docs.joobq.io/best-practices/architecture.md): Keep jobs as small adapters around independently testable services.
- [Recovery and migration](https://docs.joobq.io/best-practices/recovery.md): Recover deliberately when processes, networks, or storage fail.
- [Performance testing](https://docs.joobq.io/best-practices/performance.md): Measure completed work, tail latency, and recovery on your own workload.
- [Troubleshooting](https://docs.joobq.io/best-practices/troubleshooting.md): Start with the installed version, then follow the job through its actual processing path.
- [Documentation validation](https://docs.joobq.io/maintainers/validation.md): Reproduce the documentation checks and understand what they do not establish.
- [Automatic releases](https://docs.joobq.io/maintainers/releasing.md)


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
This site has an agentic ask interface you may use to query the documentation dynamically by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://docs.joobq.io/index.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.
