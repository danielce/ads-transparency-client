# Security Policy

## Supported Versions

Only the latest minor release receives security updates.

## Reporting a Vulnerability

If you discover a security vulnerability, please **do not** open a public issue.

Instead, report it privately:

1. Go to <https://github.com/danielce/ads-transparency-client/security/advisories/new>
2. Describe the issue, reproduction steps, and impact.

You will receive a response within 72 hours. Please do not disclose the issue publicly until a fix is released.

## Scope

This library is an **unofficial** wrapper around the public Google Ads Transparency Center web endpoint (`adstransparency.google.com`). It performs no authentication and stores no credentials.

### What is in scope
- Bugs in this library that could cause crashes, hangs, or incorrect data exposure to callers.
- Mishandling of proxy credentials supplied via the public API.

### What is **not** in scope
- Google's server-side behavior, rate limiting, or anti-abuse mechanisms.
- Reverse engineering of Google's private API contract.
- Anything caused by misuse of the library (passing untrusted input to `domain` etc. is the caller's responsibility, though basic validation is applied).

## Hardening recommendations for callers

- Set an explicit `timeout=` value rather than relying on the default.
- If using a proxy with credentials, prefer environment variables (`HTTPS_PROXY`) over inline credentials.
- Pin a specific version of this library in production dependencies.
