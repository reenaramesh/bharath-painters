# Phase 5 Authentication Infrastructure Implementation Plan

> Execute the authorized infrastructure-readiness scope. No purchases, real email, existing database writes, push or deployment.

**Goal:** Prepare secure Render/Vercel configuration, remove recovery provider timing from public production requests, and validate authentication on disposable PostgreSQL.

**Architecture:** Reuse all authentication routes, OTPs, signatures and roles. Add only a durable recovery-request queue: the public request inserts an identical job shape for every submitted identity, and an internal worker resolves eligibility and uses the existing OTP issuer. Default production auth email off. Require shared Redis for production security limits, using atomic counters and failing closed on configuration/connection failure. Leave local file and test locmem behavior unchanged.

## Tasks

1. Capture Phase 4 baseline; inspect repository deployment configuration and installed tooling. No hosted dashboard access is available.
2. Add failing tests for explicit email disable, production shared-cache guards, HTTPS/origin/proxy constraints, uniform queued recovery, one-time concurrency and frontend credential leakage guards.
3. Implement environment guards, bounded Redis options and atomic auth throttling. Add only the Redis client dependency; do not provision services.
4. Add an additive recovery-request table and internal worker command; preserve legacy signed envelopes and synchronous development behavior. Document queue rollout/rollback and operational monitoring requirements.
5. Provision a disposable local PostgreSQL cluster under ignored `.qa-temp`; run migrations and auth workflows/concurrency tests, stop only this cluster, retain its files. Never access the installed service's data directory or credentials.
6. Add safe Render/Vercel environment templates, production build validation and an offline deployment-guard matrix. Keep real email disabled and credentials server-only.
7. Run backend SQLite/PostgreSQL regressions, checks, migration drift, frontend tests, lint and build. Obtain an independent read-only security review.
8. Produce PASS/FAIL/BLOCKED report, precise file manifest, environment checklist, backup/migration/rollback/smoke-test plan and remaining hosting/Redis/live-delivery gates.

## Compatibility

The queue table is additive. No existing record is rewritten. Routes and response keys remain intact; signed request envelopes gain an optional queue UUID. Old synchronous envelopes continue working. During rollback disable new email requests and stop the worker first; retain the queue table and restart recovery for queued requests if rolling back to code without queue support.

## Verification boundaries

Only local disposable services and synthetic credentials may be used. PostgreSQL evidence must identify the isolated port/cluster and real concurrency results. Redis behavior can be unit tested offline; actual cross-process Redis connectivity must remain BLOCKED if no disposable Redis server is available. Repository settings are not proof of deployed settings or inbox delivery.
