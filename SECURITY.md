# Security

## Threat model in one paragraph

RAVEN is a research tool for structured extraction and human evaluation of radiology reports. It ingests free-text radiology reports, sends them to an LLM provider, and stores the extracted data alongside human ratings. In a real deployment, report text is **protected health information (PHI)** under GDPR and comparable regulations. RAVEN ships with a minimal single-tenant API-key check and no multi-user, auditing, or encryption-at-rest features. Treat it accordingly.

## Supported configurations

- **Local, single user, no PHI.** This is the default configuration for development and for prompt-strategy experimentation against synthetic or de-identified reports. RAVEN does not need to be publicly reachable; bind it to `127.0.0.1` only.
- **Single-tenant behind a trusted network boundary.** Set `RAVEN_API_KEY` to a long random value and require the `Authorization: Bearer <key>` header on every request. Run behind an institutional reverse proxy (TLS, IP allowlist, access logs). Do not expose RAVEN to the public internet.

## What RAVEN deliberately does NOT do

- Multi-user authentication (OAuth2 / OIDC / SSO).
- Per-user authorization, row-level access control, or audit logging of PHI access.
- Encryption at rest for the database.
- PHI minimization in logs beyond the `replace_dates()` helper. Do not log report text or patient identifiers in new code.
- Any guarantee of regulatory compliance (HIPAA, GDPR Art. 32, etc.).

If any of the above matters to your deployment, **do not deploy RAVEN as-is against real PHI**. Wrap it, fork it, or wait for those features to land.

## Reporting a vulnerability

When reporting, please include:

- RAVEN git commit / tag you are testing against.
- A minimal reproduction (request, configuration, expected vs. actual behavior).
- Whether you believe the issue is exploitable over the network.
