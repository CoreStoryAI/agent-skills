# Payloads and config

`assets/payload-schema.json` gives the shape of each payload: every field with its value type (`"<str>"`, `"<int>"`, a list, or an object). `scripts/validate_payloads.py` checks a payload against it. The viewer renders whatever the payloads hold. Ids are free-form but must match across payloads: stories cite rule ids and BER ids, rules cite their story and BER ids, components cite all three.

## stories-UC.json: the spine

- `use_case`, `subtitle`, `executive_overview`, `how_to_read`.
- `stats`: headline tiles, each `{label, value, detail}` (for example, rule count, BER count, tests passing).
- `stories[]`: each has `id` (e.g. `US-1.4`), `title`, `wave`, `owner`, `business_intent`, `narrative`, `scope_in`, `scope_out`, `legacy_rules` (rule ids), `ber` (BER ids), `target_components`, `tickets`, `acceptance_criteria`, `open_decisions` and `provenance`.
  - `business_rules[]`: each is `{br, rule, legacy_anchor, stance, note}`, where `stance` is Preserved, Modified, Missing or Discarded.
  - `parity_stance[]`: each is `{kind, text}`.

## legacy-UC.json: what the legacy system does, source-verified

- `program`, `load_module`, `title`, `subtitle`, `overview`.
- `identity[]`: each is `{property, value, confidence}`.
- `programs[]`: each is `{program, load_module, role, mq, writes, calls, side}`. Leave any field that doesn't apply as an empty string.
- `business_rules[]`: each is `{id, description, enforcement, violation, scope, confidence, mechanism, owned_by_story, ber[]}`.
  - Put the anchors (`path:start-end`) in `enforcement`.
  - Put the provenance in `confidence`: how the rule was confirmed, the tests that prove it, the CoreStory calls that fed it and its CoreStory entity ids, and any correction to CoreStory's text.
- `flow_traces[]`: each is `{program, trace}`.
- `parity_traps[]`: places where a straightforward port would get the behavior wrong.
- Optional, only for systems that have them: `message_types`, `disposition_codes`, `wka_contract` (a shared work-area flag contract), `trigger_estate` (who writes the triggers), and the matching `*_note` fields.

## target-UC.json: the forward-engineering plan

- `module`, `title`, `subtitle`, `overview`.
- `architecture`: `{style, messaging, persistence, deployment, patterns[]}`.
- `components[]`: each is `{id, name, layer, kind, tagline, description, responsibilities[], stories[], legacy_rules[], ber[], source_refs[]}`.
- `conventions_to_decide[]`.
- Optional: `error_vocabulary` with `error_note`, and `messaging[]`.

## ber-UC.json: behavioral equivalence

- `title`, `subtitle`, `target_component`, `legacy_counterpart`, `status`, `overview`, `bottom_line`, `residual_sme_check`.
- `summary_counts[]`: each is `{class, count}`. The counts must match the rows.
- `classifications[]`: each is `{id, behavior, class, proven_by, story, legacy_rules[], target_component, detail}`.
  - `class` is Preserved, Modified, Missing or Discarded.
  - `proven_by` starts with `TEST-PROVEN [differential: legacy executed]`, `TEST-PROVEN [source-read]`, `STATIC REVIEW ONLY` or `NOT BUILT`, then names the tests.

Any payload may add `extra_sections[]`: tables of `{title, note, columns[], rows[]}`, where each row's keys equal `columns`.

## config.json: what build_report.py reads

```json
{
  "report_title": "Master Traceability Report",
  "sidebar_title": "Billing system -> Python services",
  "sidebar_subtitle": "Legacy batch and online tiers\n-> Python domain services",
  "footer": "Source: <system name>, ingested with CoreStory.",
  "use_cases": [
    {"id": "UC1", "label": "UC1 · Collections", "subtitle": "One-line scope",
     "stories": "payloads/stories-UC1.json", "legacy": "payloads/legacy-UC1.json",
     "target": "payloads/target-UC1.json", "ber": "payloads/ber-UC1.json"}
  ]
}
```

Paths are relative to the config file. With one use case the report shows no switcher; with two or more it shows a tab per use case.
