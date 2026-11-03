# Authly

## Authly

- [Welcome to Authly](https://azutopia.gitbook.io/authly/readme.md): Production-ready OAuth 2.0, OpenID Connect, and FAPI authentication library for Crystal.
- [Overview](https://azutopia.gitbook.io/authly/tutorials/tutorials.md): Hands-on lessons to get you productive with Authly from scratch.
- [Getting Started: First OAuth2 Server & API](https://azutopia.gitbook.io/authly/tutorials/tutorials/getting-started.md): Build your first Crystal OAuth2 Authorization Server and Bearer-protected Resource API in 10 minutes.
- [Interactive Sign-In with PKCE & OIDC](https://azutopia.gitbook.io/authly/tutorials/tutorials/authorization-code-pkce.md): Authenticate human resource owners with Authorization Code, PKCE (S256), and OpenID Connect ID Tokens.
- [Cryptographic Challenge-Response Auth](https://azutopia.gitbook.io/authly/tutorials/tutorials/challenge-response-auth.md): Authenticate clients and resource owners using cryptographic challenge-response signatures (HMAC-SHA256, Ed25519, RSA, ECDSA).
- [Overview](https://azutopia.gitbook.io/authly/how-to-guides/how-to.md): Practical recipes for configuring Authly in production environments.
- [Implement Custom Clients, Owners & Redis Stores](https://azutopia.gitbook.io/authly/how-to-guides/how-to/custom-stores-and-models.md): Connect Authly to PostgreSQL and Redis by implementing AuthorizableClient, AuthorizableOwner, TokenStore, and ChallengeStore.
- [Protect Resource APIs & Mount in Azu](https://azutopia.gitbook.io/authly/how-to-guides/how-to/protect-resource-apis.md): Protect HTTP::Server and Azu endpoints with Authly::Handler::Bearer, RequireScope, and audience verification.
- [Enable FAPI & Advanced Security (PKCE, PAR, JARM, mTLS)](https://azutopia.gitbook.io/authly/how-to-guides/how-to/fapi-and-advanced-security.md): Harden OAuth 2.0 flows with PKCE S256 enforcement, Pushed Authorization Requests (PAR), JARM, and mTLS Certificate-Bound Tokens.
- [Configure Asymmetric Keys, Key Rotation & JWKS](https://azutopia.gitbook.io/authly/how-to-guides/how-to/key-rotation-and-jwks.md): Sign tokens with RS256/ES256, rotate signing keys with zero downtime, and publish /.well-known/jwks.json.
- [Configure Dynamic Client Registration & Device Flow](https://azutopia.gitbook.io/authly/how-to-guides/how-to/dynamic-client-registration.md): Enable RFC 7591 Dynamic Client Registration and RFC 8628 Device Authorization with rate-limiting protection.
- [Configure Social Sign-In (Google, GitHub, Apple, Microsoft, Discord)](https://azutopia.gitbook.io/authly/how-to-guides/how-to/social-sign-in.md): Configure Google, GitHub, Apple, Microsoft, Discord, and custom OAuth2/OIDC social sign-in flows.
- [Overview](https://azutopia.gitbook.io/authly/reference/reference.md): Exhaustive technical specifications for Authly's configuration, HTTP endpoints, Crystal APIs, and error codes.
- [Configuration Reference](https://azutopia.gitbook.io/authly/reference/reference/configuration.md): Complete reference of every setting, store, callback, and TTL on Authly::Configuration.
- [HTTP Endpoints & Wire Protocol](https://azutopia.gitbook.io/authly/reference/reference/http-endpoints.md): Complete HTTP wire protocol specification for every endpoint mounted by Authly::Handler.
- [Crystal API, Grants & Store Interfaces](https://azutopia.gitbook.io/authly/reference/reference/grants-and-interfaces.md): Signatures and contracts for Authly's Crystal modules, structs, classes, and store interfaces.
- [Errors & RFC 6750 Challenge Responses](https://azutopia.gitbook.io/authly/reference/reference/errors.md): Complete catalog of Authly::Error codes, HTTP status mappings, and RFC 6750 WWW-Authenticate headers.
- [Overview](https://azutopia.gitbook.io/authly/explanation/explanation.md): Architectural deep-dives into Authly's design principles, token lifecycle, and security model.
- [Architecture & Design Principles](https://azutopia.gitbook.io/authly/explanation/explanation/architecture.md): How Authly separates the Authorization Server, Resource Server, host user authentication, and storage interfaces.
- [Token Strategies & Refresh Token Lifecycle](https://azutopia.gitbook.io/authly/explanation/explanation/token-strategies-and-lifecycle.md): Trade-offs between JWT and Opaque tokens, token-type isolation, and refresh token rotation with family replay detection.
- [Security Model & Multi-Node Deployment](https://azutopia.gitbook.io/authly/explanation/explanation/security-model.md): How Authly prevents TOCTOU replay attacks, timing side-channels, algorithm confusion, and resource exhaustion.


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
This site has an agentic ask interface you may use to query the documentation dynamically by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://azutopia.gitbook.io/authly/index.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.
