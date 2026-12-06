# Changelog

## Unreleased

- The optional `headers` extra widened by measured marker split (issue #48):
  `fair-bioheaders>=0.7,<0.14.1` below Python 3.10 and `>=0.7,<0.15` from
  3.10 up, replacing `>=0.7,<0.9` (which resolved to 0.8.x/locked 0.8.0).
  The split is a transitional measure for poetry's single lock covering
  `^3.9`; pip and uv already keep 0.14.1 off 3.9 through its own
  `Requires-Python`. A follow-up will drop 3.9 and collapse the range.
- The frozen `hdr-009-stale-genome` conformance case gains a version-scoped
  `findings_if` branch (issue #48): from toolkit 0.13.1, which adopted the R4
  canonical-checksum rule, the noncanonical parent checksum is schema-rejected
  (HDR-007) before the genome link is compared; older toolkits still reach
  HDR-009. The fixture bytes are untouched, the case stays `invalid` under
  every toolkit, and `hdr-009-stale-genome-canonical` keeps carrying HDR-009
  across the range. `scripts/check_conformance.py` and
  `tests/test_conformance.py` select the branch the way
  `tests/test_header.py` already did.

- `gff3_validator.reader.iter_lines` now splits lines at a lone CR as well as
  LF and CRLF, per FAIR-bioHeaders-Specification `docs/FORMAT.md` rule R1
  ("A line ends at LF, at CRLF, or at a CR that is not followed by LF").
  Before this, a lone-CR GFF3 file was read as one unsplit line: G1 failed,
  and the feature-layer index saw zero rows with no diagnostic — a file with
  real gene rows read as `absent-layer` (#38). The CR stays on the line as
  its terminator, as it already did for CRLF, and rules strip it the same
  way. Feature-index fixtures `positive_cr`, `positive_crlf` and
  `positive_mixed` pin the row-presence outcomes (#38). The catalogue's
  GFF-SYN-005 example uses U+0007 instead of a terminator-looking CR, and
  its note records that R1 line terminators are not column content
  (question 2).
- Cross-implementation agreement re-run against
  `FAIR-bioHeaders-Tools-JavaScript` `main` after its #21 (commit
  `8fd467dab0e8`, `src/features.js` SHA-256
  `5c513a783f41e8834fb4ef009582764bb1117f2c9d9636fd5e8a7ef877620dc9`):
  **24 of 24 cases agree, 0 findings**. The three historical divergences
  (zero-row abstention, repeated `ID=`, empty `ID=`) are closed on the
  JavaScript side, `outcomes.json` re-cites the last-touch commit rather
  than `d8552f6`, and `never_scored` is now asserted against what both
  sides actually produce (#37).
- GFF-STR-015 now handles circular sequences. On a sequence with
  `Is_circular=true`, an interval that runs past the end continues at the
  start. The sequence extent is its `##sequence-region` or, if there is none,
  the `Is_circular` line's interval. So on a circular 1..1000, CDS segments
  990..1010 and 5..20 of one ID overlap at 5..10 and now warn. Before this
  they were silent. The message says when an overlap crosses the origin.
  Linear sequences are unchanged.
- The `str-015-disjunct-segments` conformance case no longer has a CDS
  (91..120) outside its parent mRNA: the mRNA now ends at 120. New case
  `str-015-circular-origin`.
- INSDC Annotation v1.0 b.vii.2 is reclassified as out of scope (Feature
  Table only) in `docs/insdc-rule-placement.md` and the GFF-STR-001 note.
  Both previously said GFF-STR-001 covers it, which is wrong: GFF-STR-001
  only reports an ID reused with a different type (#27).
- `derived_bytes` writes the gzip header OS byte as 255 explicitly. This
  makes `data/so.json.gz` byte-identical on Python 3.12, which writes the
  host value 3, so `test_derived_file_is_deterministic` passes there. CI
  adds Python 3.12. The committed file is unchanged.

- Classify the historical `tests/fixtures/valid/fhgff3_header.gff3` as core
  structure only (#33), preserving its bytes. Contrast it with the existing
  complete generated FHGFF3 release fixture under real header checks. Make
  intentional pytest header stubbing explicit in its session header and
  `Report.skipped`; verify installed core-only and headers-extra wheel modes,
  with unperformed checks reported as `not-run`. Dependency pins and runtime
  validity semantics are unchanged.

- Feature-layer index for FHGM K4 (#31, `docs/feature-index.md`): a public
  `gff3_validator.features` module (`build_feature_index`, `resolve_feature_id`,
  `FeatureIndex.resolve`) and two CLI inspection modes
  (`--list-features`, `--feature-id`) answer "how many rows carry this local ID,
  and is exactly one of them a `gene` row" — percent-decoded on both sides —
  without a validation run. Six outcomes: `found`, `not-found`, `duplicate-row`,
  `non-gene-target`, `malformed-layer`, `absent-layer`; the last two are never
  scored as a pass and never scored as a rejection (CLI exit 2, not 0 or 1),
  because a consumer that cannot see the feature layer must not certify a header.
  15 fixtures and `tests/fixtures/features/outcomes.json` are the parity artifact
  other languages are scored against; `scripts/feature_index_agreement.py` runs
  the same cases through `FAIR-bioHeaders-Tools-JavaScript` `src/features.js`
  (18/21 agree; the 3 differences are published as findings, not reconciled here).
  **No rule id is added or changed, no rule's verdict or level moves, no header is
  parsed and no findings are emitted**: the catalogue is still 85 of 91
  implemented. Standard library only, offline, and it reads plain, gzip and BGZF
  input like the rest of the core.

- GFF-STR-015 (warning, core structure) is implemented: the intervals of one
  feature ID on one seqid may not overlap. The lines of one ID "collectively
  represent a single feature" and GFF3's design objective is "an explicit
  convention for features that occupy disjunct regions" (Column 9: ID; Summary
  objective 6), so intervals that begin at or before the end reached so far are
  reported, one finding per later line; segments that only touch (31 after 30)
  are disjunct and stay silent, and the same interval twice describes one
  feature twice and is reported. It warns whether or not the SO layer is on:
  the ribosomal-slippage exception of INSDC b.iv.1 (table 2e) needs the SO
  vocabulary and is left to the INSDC/NCBI profile (#20). The engine emits it at
  the next `###` or the end of the file. One test fixture
  (`invalid/str015_overlapping_segments.gff3`) and three conformance cases
  (`str-015-disjunct-segments`, `str-015-overlapping-segments`,
  `str-015-same-interval-twice`); the catalogue is now 85 of 91 implemented.
  Placement verdict from #27 (2026-11-12).
- Add a provisional INSDC Annotation v1.0 placement review and SO questions
  19/20. Keep GFF-STR-015 as a planned, pending-SO candidate citing GFF3's ID
  semantics and disjunct-region objective. The other three candidates are
  documentation-only draft profile rules under #20. No rule logic or fixtures
  are added. Re-check the pin and all placements after INSDC publishes its
  updated specification; defer INSDC outreach until then.
- The optional `headers` extra now allows fair-bioheaders 0.8 (`>=0.7,<0.9`).
- The FAIR-bioHeaders specification repository is now `FAIR-bioHeaders-Specification`
  (renamed from `FHR-Specification`; FAIR-bioHeaders-Specification#108). Links, the rule
  catalogue's references and `docs/rules.md` use the new name.
- Header checks follow FHR-Specification docs/SCHEMA-VERSIONS.md (spec 012), through
  the toolkit: a header citing a release the toolkit does not bundle is an HDR-007
  error, `unsupported schema version`, and is not checked against another schema
  (new case `hdr-007-unsupported-schema-version`). The header cases cite
  `https://w3id.org/fair-bioheaders/fhgff3/v0.4.0` with `schemaVersion: '1.0'`, and
  the FHR genome `fhr/v0.4.0` with `'2.0'`; their checksums are recomputed. The
  `headers` extra now requires `fair-bioheaders >=0.7,<0.8`, the first release that
  bundles FAIR-bioHeaders-Specification v0.4.0, and CI installs it from PyPI.

- Update current maintainer contacts to `molik@fhref.org` and `wright@fhref.org` and project Pages links to `https://fhref.org`. Citation/package metadata and private reporting routes are checked; runtime behavior and historical notices are unchanged.

- FHGFF3 header rules HDR-004 to HDR-009 are implemented, and HDR-010 (warning:
  the header disagrees with a native directive) is new (FHR-Specification spec
  007, #48, #62). They use the FAIR-bioHeaders toolkit's own reader
  (`bioheaders.gff3.header_report`) through the optional `headers` extra, now
  `fair-bioheaders >=0.6,<0.7` (0.6.0 is the first release with FHGFF3
  support), and run only when the installed toolkit has it; otherwise a present header
  is noted with HDR-002 as before, as it is on standard input and in the
  browser. HDR-009 compares the genome link with `--genome` (FHR checksum, or
  the SeqCol ID the genome's FHR header records); a comparison that cannot be
  made is listed under skipped checks, never reported as a match. Header and
  feature findings stay separate. The conformance suite adds eight header cases
  (`headers: checked`) and an FHR-headed genome, `genomes/genome.fhr.fa`;
  `hdr-002-header-present` is now `headers: unavailable`, and
  `scripts/check_conformance.py` runs each kind only in the matching
  environment. CI installs the toolkit from a pinned commit for the header tests.
- Repository and community profiles (FHR-Specification #51, spec 009
  FR-011) and the first profile, AgBioData (#70), a draft not reviewed by
  the AgBioData GFF3 working group. A profile is a YAML file (`profiles/`,
  packaged) with its source (URL, licence, commit, date), level changes that
  can only raise core rules, its own rules (`AGB-001` to `AGB-013`, code in
  `gff3_validator/profiles/`) and the recommendations it leaves as guidance.
  `--profile ID|PATH` and `--list-profiles`; a profile selector on the web
  page and in the Galaxy wrapper. Profile findings are reported separately
  (labelled text lines, a `profile` object in JSON, a profile section in
  HTML, a SARIF tool extension) and never change core validity; profile
  errors make the exit status 1. `scripts/render_rules.py` writes
  `docs/profiles/agbiodata.md` and the mapping table in `docs/profiles.md`;
  the conformance suite gains 16 profile cases in a separate `profile_cases`
  list (status `extension:agbiodata`). JSON reports now always have a
  `profile` key (null without `--profile`).

- Sequence Ontology layer (FHR-Specification #65), following the answers
  proposed in docs/questions-for-SO.md (questions 6, 13 to 16 and 18), at
  conservative levels: SO-001 (unknown type, warning), SO-002 (malformed
  accession, error), SO-003 (not a sequence_feature, warning), SO-004
  (obsolete, warning), SO-005 (case variant or EXACT synonym, warning),
  SO-006 (Parent not part_of/member_of, warning), SO-008 (unknown SO
  Ontology_term, warning), the new SO-009 (outside SOFA, info) and
  GFF-SYN-020 (phase on a non-CDS feature, warning); SO-007 (Derives_from
  typing) is not checked. 77 of 89 rules are implemented. The package bundles
  so.obo data-version 2026-08-07 as a 53 kB derived file
  (`scripts/update_so.py`, standard library only); `--so` uses another
  so.obo; every report names the release. CDS, exon and recoded_codon
  subtypes are looked up in SO instead of listed by name (same behaviour for
  the listed names), and BIO-010 follows only part_of relations. A weekly
  workflow opens an issue when SO publishes a new so.obo.

- Document the MPL-2.0 transition for new project contributions from March 2025 onward, preserve historical permissions and third-party notices, and align README/package/citation licensing. No runtime behavior changes.

- Galaxy tool wrapper (`galaxy/`, FHR-Specification #71): `gff3_validator`,
  following the IUC standards, with HTML, JSON and SARIF reports, optional
  genome and translation table, header mode and Planemo tests on conformance
  files. To be submitted to tools-iuc once the Bioconda recipe is merged.
- Conformance suite (`conformance/`, FHR-Specification #68, spec 009
  FR-012): 92 small cases (53 valid, 39 invalid; 67 settled by GFF3 1.26, 22
  depending on an open SO question, 3 for the FHGFF3 header layer) covering
  all 68 implemented rules, with a manifest of expected verdicts and findings.
  `scripts/make_conformance.py` generates it byte-identically;
  `scripts/check_conformance.py` checks it and scores gff3-validator (full
  findings) or any other tool (exit status). CI runs it against the CLI.
  docs/EVALUATION.md adds a GenomeTools score on the specification-settled
  cases.

## 0.1.0 — 2026-10-09

First release. 68 of 88 catalogue rules are implemented; the Sequence
Ontology rules await the SO review. Also usable in the browser at
https://fair-bioheaders.github.io/gff3-validator/.


- Repository bootstrapped: package skeleton, draft rule catalogue
  (FHR-Specification #62), evaluation of existing validators (#63). Not released.
- Attribute (column 9), directive and structure rules: GFF-ATT-001 to -014
  and -016, GFF-DIR-001 to -010, GFF-STR-001 to -011, and GFF-SYN-005 to
  -010 and -012. Rules that depend on an open SO question are implemented
  only as far as the specification text settles them; each rule's notes say
  what is and is not reported. Structure state is O(number of IDs); an
  opt-in performance test measures runtime and memory.
- Biology rules BIO-001 to BIO-011 with `--genome` (plain or gzip/BGZF
  FASTA, indexed like .fai and read on demand) and `--translation-table N`
  (NCBI tables, default 1). Codon rules are warnings; codons covered by a
  `recoded_codon` child of the CDS or by `transl_except` are exempt
  (SO-Ontologies#658, pending SO). A genome that cannot be indexed exits 2.
- The JSON report's "skipped" entry for the core layer now lists the planned
  core rules instead of the checked categories.
- Reports: `--format html` (one self-contained, accessible page with its own
  CSP; findings sortable by line, rule and level; rule ids link to
  docs/rules.md; lists the layers not checked, the GFF3 and SO sources and the
  limitations) and `--format sarif` (SARIF 2.1.0 with the catalogue as rules,
  tested against the vendored OASIS schema). SARIF regions give the line; the
  GFF3 column is in each result's properties (FHR-Specification #67).
- In-browser page (`web/`, FHR-Specification #69): the wheel runs in Pyodide
  314.0.7 in a Web Worker, reading the file in slices (plain or gzip), with
  optional genome, header and translation-table options, the HTML report
  inline and JSON, SARIF and HTML downloads. A Content-Security-Policy limits
  connections to the site and the pinned Pyodide release; `pyodide.js` and
  `pyodide-lock.json` are pinned with SRI. `scripts/build_web.py` builds
  `web/dist`; `.github/workflows/pages.yml` deploys it to GitHub Pages after a
  parity check (`web/test/parity.mjs`, also a CI job) shows the same JSON,
  SARIF and HTML reports as the CLI on every fixture.
