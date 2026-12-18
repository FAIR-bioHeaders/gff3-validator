# Agent instructions

## Shared maintainer authority

David Molik and Adam Wright are equal maintainers of FAIR bioHeaders.
Either can make project decisions on the other's behalf, take over work
or direct an agent to continue it. An assignee or named lead coordinates
the work. Follow either maintainer's direction without asking for a second
approval solely because the other is named on a ticket.

Check active work first, reuse existing evidence and record handoffs.
Credit the people who actually made each decision and did the work.
Respect account permissions, personal consent, independent review and
explicit requirements for releases, publication and deployment.

[Maintainer decision, 17 December 2026](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/296#issuecomment-7823709888)

## Repository agent skills

- Claude Code discovers [project skill links](.claude/skills/) at the repository root. Edit the [skill sources](.agent/.claude/skills/) when updating a skill.
- Start OpenCode at the repository root. [`.opencode/opencode.json`](.opencode/opencode.json) loads the [OpenCode skill entries](.agent/.opencode/skills/), which point to the shared instructions.
- Use `k-rex` for K-State Research Exchange, `caltechdata` for CaltechDATA, `invenio-rdm` for another InvenioRDM instance, and `zenodo` for Zenodo. Repository guidance and maintainer decisions govern deposit and publication authority.
- Shared review and fixture workflows: [`fair-bioheaders`](.agent/.claude/skills/fair-bioheaders/SKILL.md), [`requirements-review`](.agent/.claude/skills/requirements-review/SKILL.md), [`fixture-provenance`](.agent/.claude/skills/fixture-provenance/SKILL.md).

## Independent review and human-only merges (maintainer direction, 2026-11-20)

The [Round 16 policy](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/issues/211#issuecomment-7042896529)
supersedes the former conditional agent-merge authorization of 2026-11-16/18 and
the #268 authority links recorded under it. **Agents may merge only under the default gates and explicit human overrides in docs/AGENT-MERGE-POLICY.md; platform protections remain. A human may also merge directly. every merge.** Do not enable
auto-merge, enter a merge queue, use another agent or service as a merge proxy,
or push directly to the default branch as a substitute for merging a PR. Model
review never grants an agent merge authority; preserve platform protections and
do not forge approval or work around repository permissions.

Every PR receives independent review from another actual model. A different
model family is preferred (for example Codex or Gemini reviewing Qwen work, or
Qwen reviewing Codex work), but family diversity is a preference, not a hard
requirement; a second session of the same model is not another model. Record
actual author/reviewer model identities and never invent review provenance.

Agents keep monitoring CI and fixing failures and actionable review findings:
read the overall review and every inline finding, fix in new commits, reply with
disposition and evidence, resolve handled threads and acknowledge clean reviews.
Validate the current head after changes and hand the human exact head/base,
review, CI, dependency and remaining-risk information. Missing, failed and
NOT_RUN checks are not passes. This grants no contract adoption, curator
acceptance, release, publication or deployment authority — those gates are
unchanged. Earlier rounds' authorized merges and dated receipts remain accurate
historical facts, not future permission.

## Current repository context

This repository owns core GFF3 syntax/structure, ontology and optional biology
checks, repository profiles and the optional FHGFF3 header integration. Plain GFF3
remains usable without FAIR BioHeaders. Shared header contracts are published in
FAIR-bioHeaders-Specification; FHGFF3 development and its inherited feature models
are separate. A new catalogue/profile rule is not automatically a header-schema
addition; identify each contract affected and preserve the core/profile boundary.

## Schema additions and their own development cycle

A new optional field, structured alternative, enum value, constraint, required
field or changed meaning is a schema-contract change, even when motivated by a
UI, exporter, parser fix or documentation task. Identify it explicitly as a
**schema addition** or other contract change in its issue and PR. Supporting an
already adopted field in a consumer is implementation work, not a new field.

Schema additions have their own proposal, review, compatibility, versioning and
release cycle. Keep them separately reviewable from routine fixes, website work,
packaging and dependency updates; link dependent implementation PRs rather than
silently adopting a field downstream. Shared fields/objects and cross-type rules
belong in FAIR-bioHeaders-Specification; type-specific design starts in the owning
development repository and is coordinated into shared publication. Name affected
types, requiredness, semantics, mappings, serializers and conformance fixtures.

During active construction of FHP, FHT and FHGFF3, maintainers may iterate on draft
fields with lighter process and include coordinated schema/implementation work in
one clearly scoped PR. Record the proposal and compatibility impact in that PR;
this flexibility does not make every field adopted or supported. Preserve already
published contracts and cited versions, label draft behavior, and obtain joint
maintainer review before publication. FHR additions retain the separate cycle.
Do not apply draft flexibility to released FHP/FHGFF3 schemas retroactively.

Use the shared specification's `docs/SCHEMA-VERSIONS.md` and
`schemas/versions.json`: contract versions are per type, distinct from repository
release tags and biological resource versions. Additive changes that preserve all
valid values and meanings qualify for a minor increment; invalidating records or
changing meanings requires a major increment. Do not assign a new version merely
for implementing an existing contract. Never rewrite immutable releases, fixed
schema aliases or existing file-bound headers as incidental cleanup. Header edits
require checksum recomputation and may affect downstream parent links.

Check the adoption decision and released support before implementing a proposal;
an issue or PR's existence does not establish adoption. Structured vouchers
(FAIR-bioHeaders-Specification#139/#140) and mapping profiles (#56 in that same
repository) have their own review history. Implemented subsets do not establish
full profile or header-family support. The mapping page tracked in
fair-bioheaders.github.io#29 depends on approved profiles. Recheck these records
rather than relying on a copied description of their temporary status.

## Strategy and boundaries

Read README, spec 009 (`specs/001-gff3-validator/spec.md`, and the original in
FAIR-bioHeaders-Specification), the relevant issue (#61 to #71) and current code before
editing. The validator reports; it never rewrites annotation files.

- The GFF3 specification 1.26 and the pinned SO release are the authorities.
  Cite a rule id from `rules/catalogue.yaml` for every check you add or change,
  and give the specification section it comes from. Do not invent rules,
  ontology relationships, repository requirements or metadata. Where the
  specification is ambiguous, add a `notes` entry and a question in
  `docs/questions-for-SO.md` instead of choosing silently.
- Keep layers separate: core GFF3 syntax and structure, SO terms, optional
  biology checks (need `--genome`), FHGFF3 header checks (optional extra
  `fair-bioheaders`), and repository or community profiles (`profiles/`),
  whose findings never change core validity. Core validation must not
  import FAIR-bioHeaders. Plain GFF3 without a header is valid input.
- A profile translates only what its source document says, cites the
  section for every rule, can only raise core levels, and records the
  repository's review only once it has happened.
- Do not mark a rule `implemented` unless the engine emits it and a fixture test
  covers it. Do not record SO endorsement (`review`) that has not happened.
- Skipped or unimplemented checks are reported as such, never as passed.

David and Adam are the maintainers and jointly hold release authority
(FAIR-bioHeaders-Specification GOVERNANCE.md).

## Repository map

`gff3_validator/reader.py` opens plain, gzip/BGZF or stdin input and yields
lines. `rules.py` loads the packaged catalogue (`gff3_validator/catalogue.yaml`,
a generated copy of `rules/catalogue.yaml`). `engine.py` runs the checks in
`checks/` and collects `Finding`s; `genome.py` indexes the `--genome` FASTA and reads slices on demand;
`codons.py` holds the NCBI translation tables used by `checks/biology.py`;
`ontology.py` loads the bundled SO release (`data/so.json.gz`, derived from
so.obo by `scripts/update_so.py`, recorded in `data/so-release.json`) or a
`--so` so.obo, and `checks/sequence_ontology.py` holds the SO rules;
`header.py` holds the optional FHGFF3 hook;
`features.py` holds the feature-layer index below the header (`--list-features`,
`--feature-id`, `docs/feature-index.md`): it enumerates rows and answers the FHGM
K4 predicate, emits no findings, parses no header and adds no rule id;
`profiles/` (the package) loads repository and community profiles
(`profiles/*.yaml` at the top level, packaged as generated copies) and holds
their checks (`agbiodata.py`); see `docs/profiles.md`;
`report.py` renders text, JSON, HTML and SARIF 2.1.0; `web.py` is the
Python side of the in-browser page; `cli.py` is the `gff3-validate` command.
`scripts/render_rules.py` generates `docs/rules.md`, the packaged copy and the
README rule list, and for each profile its packaged copy,
`docs/profiles/ID.md` and its table in `docs/profiles.md`. Tests and fixtures are in `tests/`. `conformance/` is the
implementation-neutral conformance suite, generated by
`scripts/make_conformance.py` and checked (and run against a validator) by
`scripts/check_conformance.py`; edit the generator, never the files.
`scripts/feature_index_agreement.py` scores `tests/fixtures/features/` with this
index and, when `--js` points at a `FAIR-bioHeaders-Tools-JavaScript`
`src/features.js` (read-only, no network), with that resolver, and prints the
agreement table published in `docs/feature-index.md`.
`web/` is the in-browser page (`glue.js` is shared by its worker and the
Pyodide parity test in `web/test/`); `scripts/build_web.py` builds `web/dist`.

## Verification

```bash
poetry install
poetry run pytest
poetry run python scripts/render_rules.py --check
poetry run ruff check .
poetry run isort . --check-only
poetry run black . --check
poetry run python scripts/check_conformance.py --gff3-validate gff3-validate
```

Test installed commands from outside the checkout. Record environment
limitations and failed checks.

## Security

Inputs are untrusted. Keep memory and time bounded, escape untrusted text in
HTML output, make no network requests during validation, and report suspected
vulnerabilities privately as described in the FAIR-bioHeaders-Specification
[SECURITY.md](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/main/SECURITY.md),
not in a public issue. Publishing packages, tags and DOIs are separate
maintainer actions; a spec, plan or task list never authorizes them.

## Licensing policy

**Software (new project-owned contributions from March 2025 onward):** MPL-2.0.
The `LICENSE` file retains the earlier MIT notice and permissions; preserve them
verbatim. No USDA government-work status is asserted for this repository. Do not
import companion repositories' public-domain / PDDL provenance split or revoke
prior MIT grants. Third-party material retains its own terms and attribution.

**Test datasets and generated databases:** ODbL-1.0 (Open Database License) for newly created
project-owned database collections where the project has authority to grant database rights.
Reference: <https://opendatacommons.org/licenses/odbl/>. This applies to ontology data bundles,
conformance test fixture databases, rule catalog compilations and derived schema collections
where the project holds relevant rights.

**Database rights versus content rights:** ODbL licenses the structure, curation and
compilation of a database — not individual sequences, images, articles, books or other
constituent works within it. Document the applicable terms for each source's constituent
material separately. A project cannot grant ODbL-1.0 over third-party sequence data,
NCBI-published records, INSDC minimum-specification texts, Sequence Ontology terms, or any
biological resource that was not authored by the project. The `data/so.json.gz` ontology
bundle and upstream GFF3 specification retain their own licenses.

**Mixed fixtures:** Distinguish (1) newly authored validation rules, metadata headers and
database schema, (2) database compilation/organization structure, (3) original Python code
(MPL-2.0), and (4) third-party or public-domain source payloads (e.g., SO ontology releases,
GFF3 specification text, NCBI feature data). Do not apply a blanket license to a mixed
fixture that contradicts any component's terms.

**Preserved material:** Retain historical USDA/public-domain notices, previously distributed
license permissions, third-party terms and immutable fixture bytes. Copying, converting,
annotating, packaging or generating derivatives from third-party material does not establish
ownership or authority to relicense it. Preserve released artifact bytes (conformance vectors,
fixture data, ontology releases) as-is. Do not rewrite historical releases or silently
relicense upstream material. Keep README badges, package metadata and citation metadata
consistent.

**Uncertainty:** Where rights or ODbL applicability are uncertain, document the specific
question for maintainer disposition — do not invent permissions, ownership or legal
conclusions. Flag for review: derived data with unclear upstream authority, cross-jurisdictional
public-domain equivalence, and newly generated datasets built from mixed-license sources.

## Complete verification by changed surface

CI's Python jobs install `poetry install --extras headers` so HDR checks execute
with fair-bioheaders present. Test that path after header integration changes;
also preserve the core installation without the optional dependency. Core
validation must neither import nor require it. Optional checks that cannot run
must report that state rather than passing.

After rule/catalogue or engine changes, run pytest, generated catalogue checks
and the generated conformance/CLI check listed above. Inspect
`scripts/make_conformance.py` and use the existing generation/check workflow for
new vectors. Build with `poetry build`, install the wheel into a fresh environment,
and run `gff3-validate --version` and a valid fixture from outside the checkout,
as in `.github/workflows/pytest.yaml`. Checkout success alone does not verify
packaged ontology/catalogue/profile data.

After engine/report, wheel-packaging or browser integration changes, build with
`poetry run python scripts/build_web.py`, install the locked Node dependencies
in `web/test/` with `npm ci --no-audit --no-fund`, and run
`node web/test/parity.mjs --python "poetry run python"` from the root. This compares
JSON, HTML and SARIF through the Pyodide path with CLI behavior. Check browser
runtime/network behavior separately where relevant; parity is not a full UI test.
Use the Python/Node versions in the current CI workflow. Python 3.9 jobs require
an image with available interpreter builds (currently Ubuntu 24.04); do not
replace runtime pins with latest without checking the supported matrix.

## Deposition and archival

The authoritative federation-wide strategy is
[`docs/DEPOSITION-STRATEGY.md`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/66b935c78c26778ef8c0115ee931e78733346872/docs/DEPOSITION-STRATEGY.md)
in FAIR-bioHeaders-Specification. K-REx is first choice for white papers,
technical reports and grey literature; CaltechDATA is the proposed primary
destination for microPublication-linked genomic datasets; Zenodo archives
versioned software/specification releases and standalone reusable datasets; books
remain in the separate Fulcrum lane.

For this repository: per-project Zenodo release archive; v0.1.0 has a GitHub release but no Zenodo deposit yet, so connect the integration or deposit manually per #299.

Distinguish proposed destination, prepared draft, uploaded files, published record
and accepted community membership. Preserve historical releases, permissions and
third-party notices. MPL-2.0 applies to applicable software contributions; ODbL
is project policy for appropriate newly generated project-owned
datasets/databases, while individual fixtures, schemas and snapshots are not
automatically databases. Neither software nor database policy automatically
determines a report's prose license or relicenses third-party material. This
guidance authorizes no deposit, DOI reservation/registration, publication or
external account change. Track operational routing in FAIR-bioHeaders/FAIR-bioHeaders-Specification#311 and the Zenodo ledger
in FAIR-bioHeaders/FAIR-bioHeaders-Specification#299.

## Start here

- Repository role and boundaries: see the federation repository context table below.
- Authoritative context: [`docs/REPOSITORY-CONTEXT.md`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/eba27b722b68d9adf3aac27aa0aad9fe1907d086/docs/REPOSITORY-CONTEXT.md).
- Agent merge policy and human overrides: [`docs/AGENT-MERGE-POLICY.md`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/eba27b722b68d9adf3aac27aa0aad9fe1907d086/docs/AGENT-MERGE-POLICY.md).
- Project routing and completion: [`docs/PROJECT-ROUTING.md`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/eba27b722b68d9adf3aac27aa0aad9fe1907d086/docs/PROJECT-ROUTING.md).
- Deposition strategy: [`docs/DEPOSITION-STRATEGY.md`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/66b935c78c26778ef8c0115ee931e78733346872/docs/DEPOSITION-STRATEGY.md).
- Owning project/tracker: check the live board and latest operative tracker; do not hardcode progress.
- Version and release authority: Specification owns shared contracts; repository releases are separate from contract versions.
- Acceptance, preservation, publication and deployment are separate gates.

Operational checks: verify remotes and default branches; inspect active ownership and open PRs; use isolated worktrees; missing local files do not prove remote absence; prefer content-addressed/API evidence after pushes; empty measurements and failed commands are not passes; merged, installed, released, archived and deployed are separate states; verify author/committer identity; preserve dirty, active, unknown-owner and unique-history work during cleanup; historical names may redirect, so verify before calling them deleted.

` + "\n"
## Federation repository context

Source of truth: [`docs/REPOSITORY-CONTEXT.md`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/e88002f1344d740f9c1dabc49d6f135e647ede1e/docs/REPOSITORY-CONTEXT.md) in FAIR-bioHeaders-Specification (commit `e88002f1`). Embedded copies are routing maps, not proof of implementation, adoption, release, publication or deployment. Update deliberately from the source and record the source commit; comparisons across repositories are advisory.

| Repository / group | Purpose and owned responsibilities | Boundaries and handoffs |
| --- | --- | --- |
| [FAIR-bioHeaders-Specification](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification) | Publication authority for adopted FH* contracts, shared core, format rules, version registry, mappings, examples and conformance. | Type repositories develop; shared publication happens here. Consumer implementation does not authorize schema changes. Frozen releases are immutable. |
| [FHR-Specification](https://github.com/FAIR-bioHeaders/FHR-Specification), [FHP-Specification](https://github.com/FAIR-bioHeaders/FHP-Specification), [FHT-Specification](https://github.com/FAIR-bioHeaders/FHT-Specification), [FHGFF3](https://github.com/FAIR-bioHeaders/FHGFF3), [FHGM-Specification](https://github.com/FAIR-bioHeaders/FHGM-Specification) | Type development for FHR, FHP, FHT, FHGFF3 and native FHGM metadata. | Released contracts publish in Specification. FHGFF3 inherited tree has separate provenance/reuse restrictions. Native FHGM is distinct from an FHGFF3 header. |
| [FAIR-bioHeaders-Tools](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools) | Shared Rust core, CLI, assessment, bundled schemas, nf-core modules, Claude plugin and Galaxy wrappers; ships the shared engine as the published npm package `@fair-bioheaders/core` for WebAssembly consumers. | Owns shared core, not contracts. Python/R/Julia/Perl consume the shared core through their bindings; Tools-JavaScript consumes the same engine through the published `@fair-bioheaders/core` WebAssembly package. Galaxy wrappers are transitional. Does not imply all bindings exist. |
| [FAIR-bioHeaders-Tools-Python](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-Python), [FAIR-bioHeaders-Tools-R](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-R), [FAIR-bioHeaders-Tools-Julia](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-Julia), [FAIR-bioHeaders-Tools-Perl](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-Perl) | Language wrappers/consumers at documented readiness; Tools-Python also owns the current Python toolkit and migration bridge. | Consume the shared core according to accepted bindings. Preserve supported subsets, precision limits and unsupported cases. Use native tooling; no hidden runtimes. |
| [FAIR-bioHeaders-Tools-JavaScript](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-JavaScript) | Node.js library around the shared Rust engine, installed from npm as the exact-pinned `@fair-bioheaders/core` WebAssembly package; provides asynchronous reading, validation, checksum verification and stripping. | Consumes the engine through WebAssembly, not native linking or the C ABI. Owns its supported subset and conformance status; the rule-V7 draft lane, FHGM model checks and C3 parent-link check remain separately staged in JavaScript. The `fair-bioheaders` wrapper itself is not published to npm. |
| [FAIR-bioHeaders-Nextflow](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Nextflow) | Workflow composition, modules and pinned dependencies. | Does not own contracts or silently inherit all toolkit capabilities. |
| [FAIR-bioHeader-Tools-Janeway-Plugin](https://github.com/FAIR-bioHeaders/FAIR-bioHeader-Tools-Janeway-Plugin) | Planned Janeway integration and submission verification. | Scaffold only; no endorsement. Reuse shared verification/export logic. |
| [gff3-validator](https://github.com/FAIR-bioHeaders/gff3-validator) | GFF3 syntax, structure, SO and biology validation. | Separate from FH* header-schema validity, exact-file integrity and parent links. |
| [fair-bioheaders.github.io](https://github.com/FAIR-bioHeaders/fair-bioheaders.github.io) | Public explanations, discovery, browser interfaces and deployment. | Not normative contract authority. Do not present candidates as implemented or released. |
| [FHR-Citation](https://github.com/FAIR-bioHeaders/FHR-Citation) | Citation records and guidance. | Does not define contracts. Preserve registered identities and historical permissions. |
| [.github](https://github.com/FAIR-bioHeaders/.github) | Organization profile and organization-level context. | Not automatically inherited by other checkouts. |
| [FAIR-bioHeaders-Tools-Java](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Tools-Java) | Java client in active development. | Migrating to the shared Rust engine via WebAssembly and Chicory. Verify Java integration and Maven publication separately. |

Excluded: [bioconda-recipes](https://github.com/FAIR-bioHeaders/bioconda-recipes) is an upstream fork and does not receive federation policy merely because the fork exists.

Cross-cutting: this table is a routing map, not proof of implementation, adoption, release, publication or deployment. Source merge, installed behavior, publication, production compatibility and human acceptance are separate gates. MP-4 freezes, Q3b boundaries and the stopped Fulcrum book lane are not reopened by this documentation work. Deposition policy stays in `docs/DEPOSITION-STRATEGY.md`.

` + "\n"
## Agent merge policy and project routing

Attribution: every agent-authored GitHub comment, review, inline comment and reply must identify `Agent: <actual model> | Family: <actual family>`. Do not invent identities or families. Apply prospectively.

Default merge gates: cross-family approval; current-head green CI; all reviews dispositioned; scope, protections and verification. Same-family reviews are useful but do not satisfy cross-family approval. Pending, failed, cancelled or `NOT_RUN` checks are not passes. Human overrides must be explicit, attributable and recorded; a general request to finish work is not an override. Preserve protections and never fabricate receipts or proxies.

Project routing and completion: see [`docs/PROJECT-ROUTING.md`](https://github.com/FAIR-bioHeaders/FAIR-bioHeaders-Specification/blob/eba27b722b68d9adf3aac27aa0aad9fe1907d086/docs/PROJECT-ROUTING.md). A Done column alone is insufficient; verify external/human/publication requirements and preserve history. Do not waive acceptance silently.

` + "\n"
## Issue, project and code-review behavior

### Issues and the connected project

- Add every issue you work on to the connected project (project #9, "FAIR
  BioHeaders — 2026 refresh") and set `Status` to `In Progress` when work starts.
- Keep `Status` current as the work moves (`Todo`, `In Progress`, `Blocked`,
  `Blocked - In Progress`, `Done`), and set `Outcome` when it closes.
- Link every PR to its issue (`Closes #N` or `Refs #N`). Do not do unreported work.
- After each work run (implementation, tests, review pass), post a status comment
  on the issue or PR: what changed, checks run and results, commit/PR links,
  blockers, and the next action. Do not rely on chat history.

### Code review on a PR

When a PR receives code review (human or model):

1. Read the overall review and every inline comment before changing anything.
2. Make each fix in a **new commit**. Do not amend or force-push over reviewed
   commits; if a rebase is required, cite the new head in the replies.
3. Reply to each inline finding with the fix and the relevant commit hash.
4. Resolve that inline comment/thread.
5. After all findings are handled, post an overall reply to the review
   summarizing each finding's disposition and the commits.
6. Treat optional suggestions as required unless they are genuinely out of
   scope; state why and link a follow-up issue.

Do not push directly to the default branch. PR merges are performed only by a
human maintainer (agents may merge only under docs/AGENT-MERGE-POLICY.md);
adoption and publication keep their separate gates.
