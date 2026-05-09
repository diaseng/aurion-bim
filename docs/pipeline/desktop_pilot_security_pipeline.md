# Aurion BIM — Desktop Pilot + Security Pipeline

## Status

Classification: CANONICAL PIPELINE ADDENDUM
Scope source: GitHub issue #3 — Installable desktop demo + paid pilot security hardening

This document aligns the new installable desktop demo and security/anti-piracy strategy with the existing Aurion BIM canonical pipeline.

---

## 1. Canonical pipeline alignment

The desktop pilot does not replace the current cloud-first pipeline.

It extends it.

Canonical rule:

```txt
GitHub = source of truth
Colab / VSCode Web = execution environment
Codex = implementation agent
ChatGPT = strategy / audit / sprint generation
Local or Colab LLM = preprocessing / triage / summaries
HF Demo = public web validation surface
Desktop Pilot = controlled installable validation surface
```

Absolute rule:

```txt
There is no parallel product.
There is no parallel demo.
Every demo is derived from the real product.
```

Therefore:

- product code comes first;
- validation comes second;
- HF update comes third;
- desktop package comes fourth;
- investor/tester/pilot distribution comes only after release checks.

---

## 2. Distribution surfaces

Aurion BIM now has four official distribution surfaces.

### 2.1 Product repository

The real system lives in:

```txt
engcleber10-del/aurion-bim
branch: main
```

This remains the source of truth for:

- frontend;
- backend;
- BIM core;
- ProjectStore;
- Vesta;
- Lares;
- Naiade;
- Saturno;
- Minerva pipeline;
- Render AI roadmap;
- HF demo;
- desktop pilot packaging.

### 2.2 HF public demo

Purpose:

- public validation;
- user testing;
- onboarding testing;
- lightweight investor preview;
- quick sharing.

Rules:

- derived from product;
- reduced public build;
- no private engines;
- no secrets;
- no complete proprietary datasets;
- feedback and smoke UX embedded where possible.

### 2.3 Desktop Pilot

Purpose:

- investor evaluation;
- private beta testers;
- paid pilots;
- offline/semi-offline presentations;
- professional trust signal.

Rules:

- derived from product;
- controlled build;
- license gated;
- traceable;
- watermarked;
- no embedded private secrets;
- no full private engines unless strictly required.

### 2.4 Future SaaS / cloud product

Purpose:

- production users;
- paid accounts;
- centralized licensing;
- collaboration;
- Minerva / Render AI / marketplace.

The Desktop Pilot must not block this future direction.

---

## 3. Build channels

### 3.1 Internal Dev Build

For development only.

Allowed:

- debug logs;
- sourcemaps;
- dev tools;
- local endpoints;
- experimental flags.

Not allowed for external users.

### 3.2 HF Demo Build

For public testing.

Contains:

- compiled frontend;
- demo API or mock API;
- reduced catalog;
- guided workflows;
- feedback mechanism.

Does not contain:

- private engines;
- full source;
- secrets;
- private datasets.

### 3.3 Investor Desktop Build

For pitch and funding conversations.

Contains:

- curated demo projects;
- short guided flow;
- Vesta / Lares / Naiade / Saturno showcase;
- watermark;
- expiring license;
- offline grace period.

Does not contain:

- complete private engines;
- unrestricted project creation;
- sensitive internal research;
- hidden roadmap internals.

### 3.4 Tester Desktop Build

For external testers.

Contains:

- guided test tasks;
- telemetry consent;
- crash/error reporting;
- feedback link;
- watermark;
- license by invitation.

### 3.5 Paid Pilot Build

For selected paid pilots.

Contains:

- named license;
- pilot terms;
- limited production workflows;
- controlled updates;
- support channel;
- release notes;
- stricter integrity checks.

---

## 4. Security doctrine

Security is layered.

Do not depend on any single anti-piracy mechanism.

Layer model:

```txt
reduced build
+ license gate
+ signed license
+ activation
+ offline grace period
+ watermark
+ telemetry consent
+ integrity manifest
+ legal terms
+ controlled distribution
+ fast update velocity
```

Important reality:

```txt
No desktop app is impossible to reverse engineer.
The goal is to reduce risk, preserve commercial control, and keep critical IP out of distributed builds.
```

---

## 5. Anti-piracy and anti-reverse-engineering boundaries

Allowed defensive measures:

- minification;
- release build without sourcemaps;
- bundle splitting;
- light obfuscation for sensitive modules;
- server-side validation for premium functions;
- license validation;
- signed license files;
- watermarking;
- build hash verification;
- release manifest;
- controlled installer distribution;
- rate limiting on activation endpoints;
- public/private key signature verification;
- crash and integrity logs with consent.

Forbidden or discouraged:

- storing secrets in the frontend;
- embedding private keys in the desktop app;
- shipping complete proprietary engines in public demo builds;
- relying only on obfuscation;
- collecting private project contents without consent;
- breaking user workflow with aggressive DRM;
- creating a forked demo that diverges from the product.

---

## 6. License architecture

Future LicenseManager fields:

```txt
licenseId
userId or email
organization
plan
channel
allowedModules
expirationDate
offlineGracePeriod
deviceFingerprintHash
buildId
signature
```

Allowed license channels:

```txt
internal_dev
investor_trial
tester_invite
paid_pilot
expired
revoked
```

Signature rule:

```txt
The app may contain the public key.
The app must never contain the private key.
The license issuer signs licenses outside the desktop app.
The desktop app verifies the signature locally.
```

---

## 7. Telemetry and privacy doctrine

Telemetry must be minimal and consent-based.

Allowed with consent:

- app open event;
- module usage;
- session duration;
- crash reports;
- error categories;
- demo flow completion;
- feedback submission;
- license status events.

Not allowed without explicit consent:

- full project files;
- private drawings;
- local file paths;
- personal documents;
- sensitive business data;
- raw model contents from paid pilots.

Required docs:

```txt
docs/legal/PRIVACY_TELEMETRY.md
docs/legal/TERMS_PILOT.md
```

---

## 8. Repository structure extension

Add or preserve:

```txt
deploy/desktop/
├── README.md
├── installer/
├── config/
├── licenses/
├── security/
└── reports/

scripts/desktop/
├── build_desktop_demo.sh
├── build_desktop_demo.ps1
├── package_release.sh
├── verify_release.sh
└── sign_placeholder.md

docs/legal/
├── LICENSE_DEMO.md
├── TERMS_PILOT.md
├── NDA_TEMPLATE.md
├── PRIVACY_TELEMETRY.md
└── IP_NOTICE.md

docs/releases/
└── <version>/
    ├── release_manifest.json
    ├── checksums.txt
    └── release_notes.md
```

---

## 9. Colab / VSCode Web pipeline integration

The desktop pipeline must run from the canonical Colab / VSCode Web environment when possible.

Expected flow:

```txt
1. Open Colab runtime
2. Clone fresh GitHub repository into /content/aurion-bim-runtime
3. Open VSCode Web through Cloudflare Tunnel
4. Run local checks
5. Use local/Colab LLM for log triage and prompt compression
6. Use Codex for implementation
7. Commit to GitHub
8. Build product
9. Build HF demo
10. Build desktop package candidate
11. Generate release reports
12. Only then distribute externally
```

Desktop builds may require OS-specific environments. If Colab cannot package a Windows installer directly, the pipeline must still generate the release plan, manifest, and build scripts, then defer actual Windows packaging to a controlled runner.

---

## 10. Mandatory pre-release gates

Before any external Desktop Pilot distribution:

```txt
npm run build: PASS
npx tsc --noEmit: PASS
npm test: PASS
npm run build:demo: PASS
playwright smoke test: PASS
HF demo still derived from product: PASS
no secrets in package: PASS
no sourcemaps in external release: PASS
license gate present: PASS
watermark present: PASS
release_manifest.json generated: PASS
checksums.txt generated: PASS
legal docs present: PASS
feedback channel present: PASS
```

If any gate fails:

```txt
DO NOT DISTRIBUTE
```

---

## 11. Roadmap insertion

Add the following roadmap lane after HF user testing and before broad paid pilots.

### Desktop-0 — Architecture Decision

Goal:

- evaluate Tauri vs Electron vs PWA vs custom local API wrapper;
- decide packaging architecture;
- produce decision report.

Output:

```txt
docs/reports/desktop_packaging_decision.md
```

### Desktop-1 — Installable Prototype

Goal:

- create first installable local app;
- open Aurion workstation;
- load demo project;
- run without development server.

### Desktop-2 — License Manager MVP

Goal:

- local license file reading;
- expiration;
- build channel;
- visible watermark.

### Desktop-3 — Signed License + Activation Mock

Goal:

- public key verification;
- mock activation flow;
- offline grace period.

### Desktop-4 — Paid Pilot Readiness

Goal:

- legal docs;
- privacy docs;
- crash report;
- feedback;
- release manifest;
- distribution checklist.

### Desktop-5 — Security Hardening

Goal:

- remove sourcemaps;
- minify;
- obfuscate only selected sensitive surfaces;
- integrity verification;
- anti-piracy report.

---

## 12. Codex prompt requirement

Every future Codex prompt related to distribution must include:

```txt
DEMO HF = build derived from product.
DESKTOP PILOT = controlled installable build derived from product.
DO NOT create parallel demo code.
DO NOT store secrets in repo or frontend.
RUN security/release checklist before external distribution.
```

---

## 13. Current classification

```txt
READY_FOR_DESKTOP_PIPELINE_PLANNING
```

Not yet:

```txt
READY_FOR_CONTROLLED_DESKTOP_PILOT
```

To reach that state, the project must complete Desktop-0 through Desktop-4 at minimum.
