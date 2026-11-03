# Azu CLI

## Azu CLI

- [Azu CLI](https://azutopia.gitbook.io/azu-cli/readme.md): Build, inspect, and improve Azu applications from one terminal workspace.
- [Installation](https://azutopia.gitbook.io/azu-cli/getting-started/installation.md): Build Azu CLI from source, check it, and add shell completion.
- [Quickstart](https://azutopia.gitbook.io/azu-cli/getting-started/quickstart.md): Create, run and extend your first Azu app in about 60 seconds.
- [Project Structure](https://azutopia.gitbook.io/azu-cli/getting-started/project-structure.md): Where everything lives in a generated Azu project, and the naming scheme the generators follow.
- [Generated UI and Navigation](https://azutopia.gitbook.io/azu-cli/getting-started/ui.md): Build and customize generated daisyUI pages with automatic application navigation.
- [Terminal UI](https://azutopia.gitbook.io/azu-cli/getting-started/terminal-ui.md): Navigate Azu's development dashboard, inspect live data, and keep your terminal under control.
- [Overview](https://azutopia.gitbook.io/azu-cli/command-reference/command-reference.md): Index of every Azu CLI command with a link to its page, the global options, environment variables and exit codes.
- [azu new](https://azutopia.gitbook.io/azu-cli/command-reference/azu-new.md): Create a new Azu project with the wizard or flags, covering project types, databases, Docker and CI, and the files it writes.
- [azu init](https://azutopia.gitbook.io/azu-cli/command-reference/azu-init.md): Prepare an existing Crystal project for the Azu CLI by creating the directories the generators write to.
- [azu generate](https://azutopia.gitbook.io/azu-cli/command-reference/azu-generate.md): Generate models, endpoints, requests, pages, services, migrations and whole CRUD scaffolds, previewed on a terminal and undoable with azu undo.
- [azu dev](https://azutopia.gitbook.io/azu-cli/command-reference/azu-dev.md): Run your app in development, rebuilding and restarting it on every source change, with a dashboard for builds, the CLI's commands, a console, requests, SQL, jobs and logs.
- [azu connect](https://azutopia.gitbook.io/azu-cli/command-reference/azu-connect.md): Monitor production from a local read-only HUD using verified SSH and sanitized metric snapshots.
- [azu joobq](https://azutopia.gitbook.io/azu-cli/command-reference/azu-joobq.md): Inspect JoobQ queues, workflow steps, retries and dead letters from a bounded terminal dashboard.
- [azu serve](https://azutopia.gitbook.io/azu-cli/command-reference/azu-serve.md): Compile and run the app with azu serve, restarting it when source or template files change. It is the older command beside azu dev.
- [azu routes](https://azutopia.gitbook.io/azu-cli/command-reference/azu-routes.md): List every route of the app with its method, path, endpoint, request and response types, as a card, a table or JSON.
- [azu config](https://azutopia.gitbook.io/azu-cli/command-reference/azu-config.md): Show the effective configuration of your app (server, TLS, templates, database, limits and more), with secrets masked.
- [azu console](https://azutopia.gitbook.io/azu-cli/command-reference/azu-console.md): Open Crystal's interpreter with your app loaded, to run code against its models and configuration without starting the server.
- [azu doctor](https://azutopia.gitbook.io/azu-cli/command-reference/azu-doctor.md): Check Crystal, shards, dependencies, the database, the environment, secrets and the port before you run the app. Read-only.
- [azu test](https://azutopia.gitbook.io/azu-cli/command-reference/azu-test.md): Run the spec suite with crystal spec under the test environment, with a watch mode and name filters.
- [azu db:\*](https://azutopia.gitbook.io/azu-cli/command-reference/azu-db.md): Create, migrate, roll back, reset, seed and inspect the database of a CQL project with the db:\* commands.
- [azu jobs:\*](https://azutopia.gitbook.io/azu-cli/command-reference/azu-jobs.md): Run JoobQ workers and inspect or manage queues using the application's native JoobQ APIs.
- [azu session:\*](https://azutopia.gitbook.io/azu-cli/command-reference/azu-session.md): Set up typed session storage with azu session:setup (cookie, Redis or memory), and clear Redis sessions with azu session:clear.
- [azu openapi:\*](https://azutopia.gitbook.io/azu-cli/command-reference/azu-openapi.md): Generate Crystal code from an OpenAPI 3.1 document with openapi:generate, and export the OpenAPI document of your app with openapi:export.
- [azu completion](https://azutopia.gitbook.io/azu-cli/command-reference/azu-completion.md): Print a bash, zsh or fish completion script for azu, with its commands and generator names.
- [Production Builds](https://azutopia.gitbook.io/azu-cli/command-reference/building-for-production.md): Compile and package an Azu app for deployment.
- [Generators Overview](https://azutopia.gitbook.io/azu-cli/generators/generators.md): What each azu generate type writes, how the files of one resource fit together, and where to read each generator in depth.
- [Scaffold](https://azutopia.gitbook.io/azu-cli/generators/scaffold.md): Generate a full CRUD resource in one command, with the model, migration, endpoints, requests, services, pages and templates.
- [Model](https://azutopia.gitbook.io/azu-cli/generators/model.md): Generate CQL ActiveRecord models and their create-table migrations from name:type attributes, with the types, modifiers and references they accept.
- [Endpoint](https://azutopia.gitbook.io/azu-cli/generators/endpoint.md): Generate Azu endpoints for CRUD actions, web (pages and 303 redirects) or API (JSON), and see the Crystal they render to.
- [Request](https://azutopia.gitbook.io/azu-cli/generators/request.md): Generate Azu::Request contracts per action, with the validations for create and update and the id for show, edit and destroy.
- [Page](https://azutopia.gitbook.io/azu-cli/generators/page.md): Generate the page response of a read action with its Jinja template, or a JSON response class in an API project.
- [Service](https://azutopia.gitbook.io/azu-cli/generators/service.md): Generate service classes for create, update and destroy, which save or delete the record a validated request describes.
- [Middleware](https://azutopia.gitbook.io/azu-cli/generators/middleware.md): Generate an HTTP::Handler skeleton for authentication, authorization, rate limiting, CORS or logging, and what it does before you edit it.
- [Component](https://azutopia.gitbook.io/azu-cli/generators/component.md): Generate an Azu::Component class with typed properties and a starter content block under src/components.
- [Spark components and live scaffolds](https://azutopia.gitbook.io/azu-cli/generators/spark.md): Generate typed Spark components and database-backed live CRUD with daisyUI, bounded paging, shared services and HTTP form fallbacks.
- [Custom Validator](https://azutopia.gitbook.io/azu-cli/generators/custom-validator.md): Generate an Azu::Validator skeleton for a record, with a valid? method and the common checks to copy in.
- [Migration](https://azutopia.gitbook.io/azu-cli/generators/migration.md): Generate a CQL migration from its name, so create, add, remove, index and drop steps come out right, with the table registered in schema.cr.
- [Data Migration](https://azutopia.gitbook.io/azu-cli/generators/data-migration.md): Generate a data migration that changes records rather than the schema, and run it with azu db:data:migrate.
- [Authentication](https://azutopia.gitbook.io/azu-cli/generators/auth.md): Generate sign up, sign in, sign out and a protected account page for a web app, with an encrypted session cookie and login throttling.
- [Channel](https://azutopia.gitbook.io/azu-cli/generators/channel.md): Generate an Azu::Channel, a WebSocket endpoint whose clients all receive every message any of them sends.
- [Mailer](https://azutopia.gitbook.io/azu-cli/generators/mailer.md): Generate a Carbon message factory and an optional JoobQ delivery job with typed, serializable parameters.
- [JoobQ](https://azutopia.gitbook.io/azu-cli/generators/joobq.md): Set up JoobQ background jobs in an existing project, and generate job classes with typed parameters that a worker runs.
- [API Resource](https://azutopia.gitbook.io/azu-cli/generators/api-resource.md): Generate a complete JSON API resource, with models, a migration, five endpoints, requests, services and response classes.
- [Configuration](https://azutopia.gitbook.io/azu-cli/advanced/configuration.md): How your app is configured (.env files and environment variables) and the few variables the CLI itself reads.
- [Custom Tasks](https://azutopia.gitbook.io/azu-cli/advanced/custom-tasks.md): Add your own tasks to a generated project and run them with bin/tasks.
- [Mission-control architecture](https://azutopia.gitbook.io/azu-cli/advanced/mission-control.md): How Azu's browser dashboard and terminal workspace share telemetry without sharing a process.
- [Troubleshooting](https://azutopia.gitbook.io/azu-cli/help/troubleshooting.md): The errors azu prints most often, grouped by symptom, with the cause and the fix for each.


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
This site has an agentic ask interface you may use to query the documentation dynamically by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://azutopia.gitbook.io/azu-cli/index.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.
