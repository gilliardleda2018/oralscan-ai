# GitHub Public Release Guide

## Recommended repository metadata

**Name:** `oralscan-ai`

**Description:**  
Open-source infrastructure for responsible AI-assisted oral lesion screening research.

**Suggested topics:**  
`oral-health`, `medical-ai`, `responsible-ai`, `computer-vision`, `multimodal-ai`,
`fastapi`, `health-research`, `public-health`, `clinical-research`, `open-source`

## Recommended protection for `main`

Use GitHub rulesets or branch protection to:

- require pull requests;
- require the `Backend / Python 3.12` and `Frontend / Node 22` CI checks;
- require conversation resolution;
- prevent force pushes and branch deletion;
- keep administrator/bypass access minimal;
- optionally require CodeQL/dependency-review checks once they are confirmed working.

## Security settings

For a public repository, enable the repository security features available to the account:

- dependency graph;
- Dependabot alerts;
- Dependabot security updates;
- code scanning / CodeQL;
- secret scanning and push protection;
- private vulnerability reporting.

Do not store deployment secrets in tracked files.

## First release candidate

Recommended tag:

`v0.1.0-rc1`

Recommended release title:

`OralScan AI Community Edition v0.1.0-rc1`

The release notes must state that this is a research release candidate, is not clinically
validated and must not be used for diagnosis or autonomous patient-care decisions.

## Important manual edit after repository creation

`.github/ISSUE_TEMPLATE/config.yml` contains a placeholder security-advisory URL:

`https://github.com/OWNER/REPOSITORY/security/advisories/new`

Replace `OWNER/REPOSITORY` with the final GitHub owner and repository name before enabling the
public issue forms.
