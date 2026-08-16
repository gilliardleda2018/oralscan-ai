# Security Policy

Security and privacy are core requirements of OralScan AI because the software is designed for research workflows that may involve clinical information and private images.

## Supported versions

Until the project publishes its first stable release, security fixes are applied to the current development line. After versioned public releases begin, this section will identify supported release branches explicitly.

## Reporting a vulnerability

**Do not open a public GitHub issue for a suspected vulnerability.**

Use the repository's private security-reporting mechanism, preferably **GitHub Private Vulnerability Reporting / Security Advisories**, when available. Include enough information to reproduce and assess the issue without attaching real patient data, clinical images, production credentials or restricted datasets.

A useful report includes:

- affected component and version/commit;
- vulnerability class and likely impact;
- minimal reproduction steps or proof of concept using synthetic/test data;
- whether authentication or a specific role is required;
- suggested mitigation, if known.

Maintainers will prioritize reports involving authentication bypass, authorization failures, signed-image URL leakage, secret exposure, unsafe file handling, patient-linked data disclosure, insecure retention/deletion behavior, audit-log leakage or dependency vulnerabilities with realistic impact.

## Coordinated disclosure

Please allow maintainers an opportunity to investigate and prepare a remediation before public disclosure. A security advisory may be published after a fix or mitigation is available.

## Sensitive information

Never include the following in a vulnerability report or public discussion:

- real patient or participant identifiers;
- clinical photographs from restricted datasets;
- production tokens, passwords or connection strings;
- HMAC/JWT/storage signing secrets;
- private dataset access credentials;
- unredacted production logs containing sensitive information.

Use synthetic examples wherever possible.

## Operational security documentation

Implementation-specific controls for JWT/RBAC, safe logging, signed image access, private storage and retention are documented in [`docs/SECURITY.md`](docs/SECURITY.md).

Data-handling requirements are documented in [`DATA_GOVERNANCE.md`](DATA_GOVERNANCE.md), and safety-critical clinical behavior is documented in [`CLINICAL_SAFETY.md`](CLINICAL_SAFETY.md).

## Scope note

The open-source project provides security controls and reference infrastructure but does not certify downstream deployments. Operators remain responsible for secure configuration, secret management, network controls, backups, incident response, legal compliance and institutional policies applicable to their environment.
