# Azu

## Azu

- [Overview](https://azutopia.gitbook.io/azu/overview.md): Typed request and response contracts, segment-tree routing and built-in real-time for Crystal web apps.
- [Getting started](https://azutopia.gitbook.io/azu/start-here/getting-started.md): Build a small Azu app in about 15 minutes: a validated endpoint, an HTML page, a test and the development dashboard.
- [Examples](https://azutopia.gitbook.io/azu/start-here/examples.md): The runnable apps in the repository's playground folder, what each one shows, and the command that starts it.
- [Everything in the box](https://azutopia.gitbook.io/azu/start-here/features.md): What Azu ships today, grouped by what you are trying to do, with a link to the guide or reference for each.
- [FAQ and troubleshooting](https://azutopia.gitbook.io/azu/start-here/faq.md): Common questions, issues, and solutions when working with Azu.
- [Migrate to 0.6](https://azutopia.gitbook.io/azu/start-here/migrate-to-0.6.md): 0.6 makes an application a value: \`Azu::App\` owns a configuration and a router, and nothing starts when you \`require "azu"\`.
- [Building a user API](https://azutopia.gitbook.io/azu/tutorials/building-a-user-api.md): Build a complete RESTful API for user management with type-safe endpoints, validation, and proper error handling.
- [Working with databases](https://azutopia.gitbook.io/azu/tutorials/working-with-databases.md): Store the users of an API in SQLite with CQL, in the files azu new generates, with one transaction per request.
- [Adding WebSockets](https://azutopia.gitbook.io/azu/tutorials/adding-websockets.md): Add real-time features to your Azu application using WebSocket channels.
- [Building live components](https://azutopia.gitbook.io/azu/tutorials/building-live-components.md): Create real-time, interactive UI with Azu's live components, called Spark components.
- [Testing your app](https://azutopia.gitbook.io/azu/tutorials/testing-your-app.md): Write tests for an Azu application: endpoints, request contracts, WebSocket channels and live components.
- [Deploying to production](https://azutopia.gitbook.io/azu/tutorials/deploying-to-production.md): Deploy an Azu application to a production environment.
- [Create an endpoint](https://azutopia.gitbook.io/azu/how-to-guides/create-endpoint.md): Create type-safe HTTP endpoints in Azu.
- [Handle parameters](https://azutopia.gitbook.io/azu/how-to-guides/handle-parameters.md): Extract and work with request parameters.
- [Return different formats](https://azutopia.gitbook.io/azu/how-to-guides/return-different-formats.md): Return JSON, HTML, text, and other response formats.
- [Publish your OpenAPI document](https://azutopia.gitbook.io/azu/how-to-guides/publish-openapi.md): Serve your app's OpenAPI document, show it in Swagger UI, keep a copy in git that CI checks, and add what Azu cannot infer.
- [Mount an app under a prefix](https://azutopia.gitbook.io/azu/how-to-guides/mount-an-app.md): Serve a second Azu::App below a path of your app, link into it, guard it with middleware and test it.
- [Run several apps in one process](https://azutopia.gitbook.io/azu/how-to-guides/run-several-apps.md): Serve two Azu::App values on two ports from one program, stop one of them, and combine them with the include Azu facade.
- [Validate requests](https://azutopia.gitbook.io/azu/how-to-guides/validate-requests.md): Add validation to your request contracts.
- [Handle validation errors](https://azutopia.gitbook.io/azu/how-to-guides/handle-validation-errors.md): Handle and respond to validation errors in your Azu application.
- [Handle file uploads](https://azutopia.gitbook.io/azu/how-to-guides/handle-file-uploads.md): Accept and process file uploads in Azu.
- [Validate file types](https://azutopia.gitbook.io/azu/how-to-guides/validate-file-types.md): Validate uploaded file types for security.
- [Handle errors gracefully](https://azutopia.gitbook.io/azu/how-to-guides/handle-errors-gracefully.md): Catch, format, log and report errors in your Azu application.
- [Create custom errors](https://azutopia.gitbook.io/azu/how-to-guides/create-custom-errors.md): Create custom error types for your Azu application.
- [Debug exceptions](https://azutopia.gitbook.io/azu/how-to-guides/debug-exceptions.md): Read Azu's development exception page, open frames in your editor, find every error in the dev dashboard, and add likely causes and signals of your own.
- [Create custom middleware](https://azutopia.gitbook.io/azu/how-to-guides/create-custom-middleware.md): Write your own handlers.
- [Add logging](https://azutopia.gitbook.io/azu/how-to-guides/add-logging.md): Log requests and your own events in an Azu application.
- [Use sessions](https://azutopia.gitbook.io/azu/how-to-guides/use-sessions.md): Azu reads sessions through \`Azu::SessionAdapter\`, which the \`session\` shard fills.
- [Authenticate and authorize requests](https://azutopia.gitbook.io/azu/how-to-guides/authenticate-and-authorize.md): Set up JWT, Bearer, or Authly authentication, declare role and scope rules on endpoints, and audit state-changing requests.
- [Protect forms and APIs](https://azutopia.gitbook.io/azu/how-to-guides/protect-forms-and-apis.md): Add CSRF protection to forms and JavaScript calls, CORS to an API, a rate limit to the login, and the headers that matter behind a proxy.
- [Render HTML templates](https://azutopia.gitbook.io/azu/how-to-guides/render-html-templates.md): Render HTML templates with Azu's Crinja template engine (Jinja2 syntax).
- [Enable hot reload](https://azutopia.gitbook.io/azu/how-to-guides/enable-hot-reload.md): See template changes without restarting the server during development.
- [Localize your app](https://azutopia.gitbook.io/azu/how-to-guides/localize-your-app.md): Translate pages and messages into several languages and serve each visitor in the one their browser asks for.
- [Create a WebSocket channel](https://azutopia.gitbook.io/azu/how-to-guides/create-websocket-channel.md): Accept WebSocket connections with \`Azu::Channel\`.
- [Broadcast messages](https://azutopia.gitbook.io/azu/how-to-guides/broadcast-messages.md): Channels and Spark components exchange messages through topics of \`Azu::PubSub\`.
- [Build a live component](https://azutopia.gitbook.io/azu/how-to-guides/build-live-component.md): A live component keeps its state on the server.
- [Stream server-sent events](https://azutopia.gitbook.io/azu/how-to-guides/stream-server-sent-events.md): Push a live feed from an endpoint to the browser with server-sent events, fed by \`Azu::PubSub\` and resumed after a reconnect.
- [Define a schema](https://azutopia.gitbook.io/azu/how-to-guides/define-schema.md): Describe your database with CQL's schema DSL.
- [Create models](https://azutopia.gitbook.io/azu/how-to-guides/create-models.md): Create CQL models that map to your database tables.
- [Run migrations](https://azutopia.gitbook.io/azu/how-to-guides/run-migrations.md): Create and run database migrations with CQL.
- [Query data](https://azutopia.gitbook.io/azu/how-to-guides/query-data.md): Query data with CQL models.
- [Handle transactions](https://azutopia.gitbook.io/azu/how-to-guides/handle-transactions.md): Use database transactions with CQL for atomic operations.
- [Set up a memory cache](https://azutopia.gitbook.io/azu/how-to-guides/setup-memory-cache.md): The memory store is the default: with no configuration \`Azu.cache\` already stores up to 1000 entries for an hour each, evicting the least recently used.
- [Set up a Redis cache](https://azutopia.gitbook.io/azu/how-to-guides/setup-redis-cache.md): Make \`Azu.cache\` use Redis, so several processes or servers share one cache that survives restarts.
- [Run background jobs](https://azutopia.gitbook.io/azu/how-to-guides/background-jobs.md): Enqueue work from an endpoint and process it in a separate worker process.
- [Test endpoints](https://azutopia.gitbook.io/azu/how-to-guides/test-endpoints.md): Write specs for Azu endpoints with \`Azu::Testing::Client\`: requests, contracts, authentication, CSRF, redirects and time.
- [Test WebSockets](https://azutopia.gitbook.io/azu/how-to-guides/test-websockets.md): Test \`Azu::Channel\`s and Spark live components with \`Azu::Testing\`: messages, broadcasts, refusals and the Spark wire protocol.
- [Optimize endpoints](https://azutopia.gitbook.io/azu/how-to-guides/optimize-endpoints.md): Make Azu endpoints faster.
- [Optimize database queries](https://azutopia.gitbook.io/azu/how-to-guides/optimize-database-queries.md): Improve database performance in an Azu application that uses CQL.
- [Monitor performance in development](https://azutopia.gitbook.io/azu/how-to-guides/monitor-performance.md): Record request, cache and component metrics with the performance monitor, and read them from code or as a report.
- [Use the dev dashboard](https://azutopia.gitbook.io/azu/how-to-guides/use-dev-dashboard.md): Mount the development dashboard with the performance monitor that fills it, open it, and find what each tab shows.
- [Configure production](https://azutopia.gitbook.io/azu/how-to-guides/configure-production.md): Configure your Azu application for production deployment.
- [Deploy with Docker](https://azutopia.gitbook.io/azu/how-to-guides/deploy-with-docker.md): Containerize your Azu application and run it with Docker.
- [Scale horizontally](https://azutopia.gitbook.io/azu/how-to-guides/scale-horizontally.md): Run several Azu processes behind one load balancer: keep shared state out of the process, give every process the same secrets, and let real-time traffic cross processes through Redis.
- [Shut down gracefully](https://azutopia.gitbook.io/azu/how-to-guides/graceful-shutdown.md): See what happens to requests, streams and WebSockets when an Azu app is told to stop, and make a long-lived response cooperate.
- [App](https://azutopia.gitbook.io/azu/reference/app.md): \`Azu::App\`: an application as a value, with its configuration, router, handler chain and lifecycle; the \`include Azu\` facade and the \`Azu\` module functions.
- [Router](https://azutopia.gitbook.io/azu/reference/router.md): \`Azu::Router\`: declare routes (verbs, \`endpoint\`, \`ws\`, \`scope\`, \`mount\`), how requests are matched, and what a request that matches no route gets.
- [Endpoint](https://azutopia.gitbook.io/azu/reference/endpoint.md): Endpoints handle HTTP requests with type-safe request and response contracts: route macros, the helpers of \`call\`, request access and redirects.
- [Authentication and authorization](https://azutopia.gitbook.io/azu/reference/auth.md): \`Azu::Auth\`, \`Azu::Access\`, \`Azu::RouteOptions\`, and \`Azu::Handler::Authentication\`: principals, authenticators, role hierarchies, permissions, OAuth 2.0 scopes, and check-order guarantees.
- [Request](https://azutopia.gitbook.io/azu/reference/request.md): Request contracts define the expected shape of incoming request data and the validation rules it must pass.
- [Response](https://azutopia.gitbook.io/azu/reference/response.md): Response objects define how endpoint results are rendered to clients: built-in types, errors, headers and status.
- [Content negotiation](https://azutopia.gitbook.io/azu/reference/content-negotiation.md): One response type renders itself as HTML, JSON, XML or plain text, and the request's \`Accept\` header picks the format.
- [Streaming and server-sent events](https://azutopia.gitbook.io/azu/reference/streaming.md): Keep the connection open and write the body in pieces, as a chunked stream or as server-sent events.
- [Error types](https://azutopia.gitbook.io/azu/reference/error-types.md): Azu's built-in error types, the status each one answers with, and the body it is written as.
- [Built-in handlers](https://azutopia.gitbook.io/azu/reference/built-in.md): Every middleware handler Azu ships in \`Azu::Handler\`: what it does, its options and where it goes in the chain.
- [Handler pipeline](https://azutopia.gitbook.io/azu/reference/handler-pipeline.md): Compose a chain of HTTP handlers with \`Azu::HandlerPipeline\`, and how it differs from the handler array an app starts with.
- [Session adapter](https://azutopia.gitbook.io/azu/reference/session-adapter.md): The seam through which templates, the CSRF session token store and the test client reach your session library.
- [OpenAPI](https://azutopia.gitbook.io/azu/reference/openapi.md): Generate an OpenAPI 3.1 document from your endpoint contracts, serve it, and know what it cannot describe.
- [Testing](https://azutopia.gitbook.io/azu/reference/testing.md): Drive an \`Azu::App\` in process from a spec: HTTP requests, typed calls, cookies, sessions, CSRF, time and WebSockets, with no socket.
- [Channel](https://azutopia.gitbook.io/azu/reference/channel.md): Handle a WebSocket connection with \`Azu::Channel\`: callbacks, instance methods, origin checks, topics and shutdown.
- [PubSub](https://azutopia.gitbook.io/azu/reference/pubsub.md): The topic bus channels, Spark components and Presence share: subscribe, broadcast, the in-memory and Redis backends, and writing a backend of your own.
- [Presence](https://azutopia.gitbook.io/azu/reference/presence.md): Track who is in a topic across processes with \`Azu::Presence\`, and receive join and leave diffs.
- [Component](https://azutopia.gitbook.io/azu/reference/component.md): Static HTML with \`Azu::Component\` and live, server-rendered views with \`Azu::Spark::Component\`: declarations, lifecycle, socket, bindings and testing.
- [Spark JavaScript client](https://azutopia.gitbook.io/azu/reference/spark-client.md): The browser half of Spark: serving the script, the connection lifecycle, event delivery, compressed frames, the client API, accessibility, patches, CSP and rehydration.
- [Spark benchmarks](https://azutopia.gitbook.io/azu/reference/spark-benchmarks.md): The Spark benchmark suite in \`benchmark/spark/\`: how to run it, what it measures and how to read and compare its results.
- [Configuration options](https://azutopia.gitbook.io/azu/reference/options.md): Every option of \`Azu::Configuration\`, with its type, default and environment variable.
- [Spark configuration](https://azutopia.gitbook.io/azu/reference/spark.md): Every setting of Spark live views: its type, default, environment variable and meaning, and the signing secret rule.
- [Environments](https://azutopia.gitbook.io/azu/reference/environments.md): Exactly which Azu behaviours depend on the environment, and how to set and check it.
- [Azu::Env](https://azutopia.gitbook.io/azu/reference/env.md): The one place an application reads its environment: \`.env\` files, typed accessors and secrets.
- [Templates and Renderable](https://azutopia.gitbook.io/azu/reference/renderable.md): How \`Azu::Templates\` finds, compiles, reloads and escapes templates, and how \`Azu::Templates::Renderable#view\` renders one with the request's variables.
- [Template engine](https://azutopia.gitbook.io/azu/reference/engine.md): The syntax of Crinja, Azu's Jinja2-compatible template engine: variables, tags, inheritance, includes, macros, filters, tests and operators.
- [Template helpers](https://azutopia.gitbook.io/azu/reference/helpers.md): Azu's built-in template helpers: forms, links, endpoint URLs, assets, dates, numbers, HTML and internationalization.
- [Cache](https://azutopia.gitbook.io/azu/reference/cache.md): The application cache: string values under keys, with a TTL, in memory or in Redis.
- [Redis](https://azutopia.gitbook.io/azu/reference/redis.md): The one Redis layer the cache, PubSub and Presence share: its config, pool, retries, health check and shutdown.
- [Instrumentation](https://azutopia.gitbook.io/azu/reference/instrumentation.md): Subscribe to cache operations, Redis calls and Spark component steps, and hook into an app's start, through \`Azu::Instrumentation\`.
- [Clock](https://azutopia.gitbook.io/azu/reference/clock.md): The time source behind every TTL, window and token lifetime in Azu, and the fake clock that lets a spec move time instead of sleeping.
- [CQL bridge](https://azutopia.gitbook.io/azu/reference/cql-bridge.md): Build CQL models from request contracts, responses from models, and run each request in a CQL transaction.
- [Dev tools](https://azutopia.gitbook.io/azu/reference/azu-dev.md): What \`require "azu/dev"\` adds: the dev dashboard and performance monitor handlers, the metrics they share, the reporters, and the profiler, memory leak detector and benchmark helpers.
- [Database dashboard](https://azutopia.gitbook.io/azu/reference/database-dashboard.md): How the dev dashboard's Database tab records every SQL statement an Azu app runs, how to set it up with CQL, and how another ORM can feed it.
- [CQL API](https://azutopia.gitbook.io/azu/reference/cql-api.md): The CQL ORM as Azu apps use it: schemas, adapters, tables, models, CRUD, associations, callbacks, scopes, transactions and errors.
- [Query methods](https://azutopia.gitbook.io/azu/reference/query-methods.md): Every CQL model query method: retrieval, filtering, ordering, limits, selection, aggregates, joins, batches, bulk writes, locking and raw SQL.
- [Database validations](https://azutopia.gitbook.io/azu/reference/validations.md): The rules, messages, custom validators and lifecycle of CQL model validations (\`CQL::ActiveRecord::Validations\`).
- [Breaking changes](https://azutopia.gitbook.io/azu/reference/breaking-changes.md): The breaking changes between Azu versions, and how to migrate across each one.
- [Architecture overview](https://azutopia.gitbook.io/azu/concepts/overview.md): How the parts of Azu fit together: the app, the handler chain, the router, endpoints and the real-time layer.
- [Apps, configuration and scope](https://azutopia.gitbook.io/azu/concepts/apps-and-scope.md): Why an Azu app is a value, how code finds the configuration of the app serving it, what each app owns and what the process shares, and what a mount is.
- [Request lifecycle](https://azutopia.gitbook.io/azu/concepts/request-lifecycle.md): An HTTP request passes through an Azu application in eight stages, from the socket to the response.
- [Endpoints](https://azutopia.gitbook.io/azu/concepts/endpoints.md): The concept of endpoints in Azu and how they provide a structured approach to handling HTTP requests.
- [Contracts](https://azutopia.gitbook.io/azu/concepts/contracts.md): A contract is a type that states the shape of the data an endpoint takes or returns, so the compiler can check every use of it.
- [Middleware](https://azutopia.gitbook.io/azu/concepts/middleware.md): Azu's middleware, called handlers, and how they enable cross-cutting concerns.
- [Real-time](https://azutopia.gitbook.io/azu/concepts/real-time.md): How Azu does real-time communication: WebSocket channels for your own message protocol, the PubSub bus that connects them, and Spark live components for server-rendered UI.
- [Components](https://azutopia.gitbook.io/azu/concepts/components.md): The ideas behind Azu's components.
- [Spark live views](https://azutopia.gitbook.io/azu/concepts/spark-live-views.md): Spark keeps server-rendered components in sync with the browser over a WebSocket, in the spirit of Phoenix LiveView.
- [Type safety](https://azutopia.gitbook.io/azu/concepts/type-safety.md): Azu uses Crystal's type system so that the shape of every request, response and endpoint is checked when the application compiles.
- [Performance design](https://azutopia.gitbook.io/azu/concepts/performance-design.md): What Azu does to keep the work per request small, what it does not do, and how to measure your own application.
- [Request-path performance and concurrency](https://azutopia.gitbook.io/azu/concepts/request-path-performance.md)
- [Development setup](https://azutopia.gitbook.io/azu/contributing/setup.md): How to get a working checkout of Azu, run its specs and checks, and try a change.
- [Code standards](https://azutopia.gitbook.io/azu/contributing/standards.md): The conventions used in the Azu source.
- [Documentation style](https://azutopia.gitbook.io/azu/contributing/docs-style.md): The rules every page under docs/ follows, and which GitBook block to use for what.
- [Development roadmap](https://azutopia.gitbook.io/azu/contributing/roadmap.md): Where Azu is heading and where contributions help most.


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
This site has an agentic ask interface you may use to query the documentation dynamically by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://azutopia.gitbook.io/azu/index.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.
