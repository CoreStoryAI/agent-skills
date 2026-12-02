---
name: traceability-report
license: MIT
description: "Build a Master Traceability Report for one capability of a codebase CoreStory has ingested: user stories, source-verified legacy business rules with file:line anchors, target components, and a behavioral equivalence classification per rule backed by named tests, rendered as one standalone HTML report plus an audit trail of every CoreStory call. Use when asked for a traceability report, a modernization spec that ties rules to code, stories to rules, or an equivalence report for a forward-engineered component."
---

# Master Traceability Report

> On hosted CoreStory the tools are prefixed `v3_` (e.g. `v3_rules_for`), take a `project_id` (from `list_projects`), and there is no `status`/`init`/`ingest`: start with `v3_corpus_info`. When following a `next_call`, use the `v3_` name and the same `project_id`.

Output, under `traceability/` (or the folder the user names):

- `payloads/{stories,legacy,target,ber}-<UC>.json`: four payloads per use case, shaped like `assets/payload-schema.json`.
- `audit-<UC>.jsonl`: one line per CoreStory call.
- `FINDINGS-<UC>.md`: the hard rules, where CoreStory's text was wrong, and gaps.
- `report.html` and `audit-trail.html`, built with the scripts in `scripts/`.
- If the user asks for forward engineering: the target code and its tests, plus the recorded test run.

The report is a two-sided traceability tree: **stories → legacy business rules (file:line) → target components → equivalence classifications backed by tests.** One use case is one capability, or one slice of one. Do one use case at a time.

## 1. Preflight

Call `status` if available, then `corpus_info`. Proceed only if `status.state` is `snapshot_selected`, the latest ingest has not `failed`, and the `sao:Rule` count is above zero; otherwise relay `status.next_step` and stop. Never call `init` or `ingest` without the user's explicit OK; `ingest` spends their model-provider money. Record the snapshot id: it goes in every payload's provenance.

Start `audit-<UC>.jsonl` now and append one line per CoreStory call for the rest of the task:

```json
{"seq": 1, "ts_utc": "2026-01-01T12:00:00Z", "use_case": "UC1", "tool": "rules_for", "purpose": "rules evidenced in the nightly batch step", "query": "{\"path\": \"batch/run.cbl\"}", "result_summary": "37 rules", "fed_rules": ["BR-04", "BR-05"]}
```

`fed_rules` lists the report's rule ids that the call contributed to. Fill it in when the rule ids exist. Leave it empty for calls that fed nothing, and log those calls too.

## 2. Pick the use case and walk the graph

1. Capabilities are not searchable. Reach them from any rule: `connections(rule_id)` to its `plot:Content`, then `connections(content)` to its `plot:File`, then `connections(file)` to the `plot:Revision`. Then `connections(revision, predicates:["plot:feature_manifest/v1"])`, then `connections(manifest, predicates:["plot:has_capability/v1"])`. Use the related entity's `entity_id`, never the `edge_id`. Never call `entity` on the manifest (about 135 KB).
2. Open the capability with `entity(capability_id)` for its summary and features. If the user named a business area, pick the capability that matches it. If not, ask, or pick one and say why.
3. For each feature: `entity(feature_id, include:["description"])` gives its summary and the symbols it cites. Note the files those symbols live in.
4. Rules are not linked to features, so join them by code. For each cited file, call `rules_for(path)` and follow `next_call` to the end. Add a concept sweep with `search(query, kind:"sao:Rule")` for the capability's key terms, because `search` hits can reach code the features never cite. Treat every rule as a **candidate**.
5. For each candidate you keep: `entity(entity_id, include:["description","evidence"])` gives the statement, values, the verbatim quote and the line span. Record the rule's CoreStory entity id.

Keep the scope readable: about 12 to 20 legacy rules and 5 to 8 stories per use case. Choose the hardest rules — the ones that cross files, sit on unreachable branches, depend on ordering, come from config that nothing reads, or involve rounding — and include the obvious rules the stories need.

## 3. Verify every rule against source

`read_file(path, start_line, end_line)` on every evidence span, then read outward until you understand what the code does. For each rule, record:

- **Anchor:** `path:start-end` for the lines that enforce it. Resolve anchors by matching text in the real file, never by copying a line number from a summary.
- **Enforcement:** where the check runs or the update happens on the execution path, and what happens on violation.
- **Scope:** every path, some paths, or one screen or job only. Name the tiers when a rule exists in more than one, and say where they disagree.
- **How it's detected:** call a rule **hard** when a plain grep or a single-file read would miss it or get it wrong. Say why.
- **CoreStory accuracy:** `confirmed`, `corrected` or `not in CoreStory`. **Source wins.** When CoreStory's statement is wrong or partial, write the correct behavior and record the difference in the rule's provenance and in FINDINGS. Never silently fix it.

Values (literals, rates, thresholds, table entries) come from the source lines, not from a summary. A field, constant or config key that nothing reads, or a branch that can't be reached, is `declared-not-enforced`. That's a finding, not a rule to port.

## 4. Stories, then target design

- **Stories** (`stories` payload): each story owns a set of legacy rules and states its parity stance per rule: Preserved, Modified, Missing or Discarded. Give each story a business intent ("As a …, I want …, so that …"), scope in and out, acceptance criteria, open decisions and provenance (rule ids, CoreStory entity ids, snapshot).
- **Target design** (`target` payload): components in the target language and architecture the user chose. For each component, list its responsibilities, the stories it serves, the legacy rules it carries, its BER rows, and its source references. When legacy tiers disagree, give each answer its own component and flag the disagreement rather than choosing one. List conventions still to decide.

## 5. Behavioral equivalence

Write one BER classification per legacy rule (`ber` payload). The class is exactly one of `Preserved`, `Modified`, `Missing` or `Discarded`. `proven_by` must say how the class is supported:

- `TEST-PROVEN [differential: legacy executed]`: the legacy program was built and run on the same input as the target, the outputs were compared, and the named tests passed in the recorded run.
- `TEST-PROVEN [source-read]`: the named tests passed, but they assert behavior as read from source (a source scan, a unit test of the target alone). Say which on the test's first line.
- `STATIC REVIEW ONLY`: no passing test covers it.
- `NOT BUILT`: the target does not implement it.

Never write TEST-PROVEN unless the named test passed in the recorded run (keep the JUnit XML or the log). Run the legacy where it builds; differential tests are the strongest evidence this report can offer. Build scratch copies outside the source tree, and never modify the legacy source. Preserve legacy behavior that looks unintended, and flag it for a domain expert instead of fixing it. List what an SME must decide before cutover.

## 6. Findings, then build the report

`FINDINGS-<UC>.md` covers:

- The hard rules, with anchors and why each is hard.
- Where CoreStory was wrong or incomplete, and what source reading or execution changed.
- What CoreStory did not say.
- Gaps: not built, not executed, and unknown from the code alone.

Check every payload against the shape, then build:

```bash
python3 scripts/validate_payloads.py traceability/payloads/*-UC1.json
python3 scripts/build_report.py traceability/config.json traceability/report.html
python3 scripts/build_audit.py --title "<system name>" traceability/audit-*.jsonl traceability/audit-trail.html
```

`config.json` names the report and lists the use cases. Its paths are relative to the config file; the format is in `scripts/build_report.py` and `references/payloads.md`. Open both HTML files and check that every chip resolves to a rule, story, component or BER row.

## Honesty rules

- Every legacy rule has a file:line anchor you read yourself.
- Do not say CoreStory found a rule unaided if source reading or execution was needed to get it right. Do not present CoreStory's text as verified behavior.
- BER status is truthful: TEST-PROVEN needs a passing named test, and the proof text says whether the legacy was executed.
- No invented numbers. No cost or time estimates you cannot support.
- CoreStory reads and indexes code. It does not run it. Any execution in this report was done by you, outside CoreStory; say so.
- The graph describes the ingested snapshot, not necessarily the working tree.

End `FINDINGS-<UC>.md` with `## Not verified`: rules not read back against source, rules not executed, files or flows not reached, paginated results not exhausted. Do not call the report complete.
