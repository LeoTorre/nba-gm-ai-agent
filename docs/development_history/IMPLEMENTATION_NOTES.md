# Development record - 24 November 2026

## Audit and design choices

Authoring tool: Codex. Evaluated model: none called during this stage. Experimental
harness remains OpenCode. The assignment and theory documents were read as reference
material; their classroom approval prompts and setup examples were not treated as new
user instructions or authorization for providers, messages or publishing.

The authoritative working copy for this session is the outer NBA_GM_CODEX_HANDOFF
folder. A nested duplicate and older sibling workspaces were observed and left intact.
Raw SHA-256 checks cover nested raw directories too. The delivered package manifest is
preserved; new outputs are recorded separately rather than editing its historical hashes.

Outputs from `nba_gm_opencode/src/first_version.py audit`:

- `results/development_audit/audit.json`: source table row counts, reference hashes,
  230 validated case views / 1,882 history observations, and 55 base-trade records
  split into 5 practice and 50 test; none marked independently verified.
- `results/development_audit/raw_sha256.json`: 60 raw-file hashes including nested
  copies; 30 canonical packaged raw files also matched the supplied package manifest.
- No case rows were dropped or modified. 230 case views select down to 30 practice
  views for development, excluding 200 held-out primary views from baseline evaluation.

The first-stage choices add two transparent numerical baselines, practice-only
execution, strict input checks, a schema validator, a read-only review page and a
prepared-only OpenCode path. No original code was overwritten. No regeneration of the
historical selection or answer keys took place. The baseline's scoring transform,
fixed confidence and tie rule are documented in FIRST_VERSION.md. They are not frozen
research choices and do not alter plan.md.

## Theory connection after reading

The supplied Knowledge for Agents lecture distinguishes labels (taxonomy), entities,
relations and rules (ontology), and retrieval of task-specific instructions (skills).
The first stage applies this concretely: ACCEPT/REJECT form a fixed decision vocabulary;
Proposal, PlayerSeason and Asset have explicit relations and units; cutoff and unique
row rules become executable checks. See data/PUBLIC_CASE_DICTIONARY.md. The existing
OpenCode skill is preserved and copied only for prepared experimental workspaces.
These design choices make outputs checkable; they do not themselves establish decision
quality or prove a pressure effect. See lecture pages 4, 23, 28-33 and 37-48.

The assignment grades analysis, reflection and verification separately. The professor's
real/altered and known-direction guidance requires care about perspective: replacement
weakens the incoming offer only for the identified receiving side. Occurrence of a real
trade is not a correct-accept label. Hindsight WS stays a noisy retrospective proxy.

## Observed issues and limits

The first offline demo failed because the bundled Python has no jsonschema package.
Its failed metadata is retained. A standard-library validator for the exact schema
keywords in this project replaced that new dependency; malformed enum, bounds, boolean,
missing evidence and nonfinite numeric outputs are tested. Unsupported schema keywords
fail closed. The original model runner still has its original dependency requirements.

PDF text extraction initially failed because pymupdf was unavailable, then because
the console encoding could not print a glyph. Extraction succeeded using bundled pypdf
and UTF-8 console output. Extracted texts are in results/development_audit; representative
brief and theory pages were rendered and visually inspected.

Source dictionary rows often say only 'Source field; see prefixes and unit conventions'.
The new public-case dictionary improves the evaluated input schema; full field-by-field
source provenance/units still needs review. Historical trade review, hand checks and
calibration have not been invented or marked complete.

## Proposed next design work (not a plan change)

1. Independently review historical packages and pre-trade information cutoff dates.
2. Agree the production objective, baseline rules, repeated-run count, model/settings,
   pairing, uncertainty estimates and missing-output handling before test outputs.
3. Validate OpenCode permissions and context isolation in a fresh practice session,
   checking current free-provider availability before a small pilot.
4. Add verified at-date roster/contract facts and explicit synthetic preference profiles
   separately; investigate pick valuation with documented assumptions and sensitivity.
5. Add pressure-pair scoring and independently recompute any eventual headline result.

Tests and offline demonstrations are engineering evidence, not formal benchmark scores
or manual verification. No claim is made that filesystem copying prevents recognition
or supplies an operating-system sandbox.
