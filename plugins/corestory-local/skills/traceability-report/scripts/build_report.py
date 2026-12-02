#!/usr/bin/env python3
"""Build a standalone Master Traceability Report HTML file.

Usage: python3 build_report.py <config.json> <out.html>

Config format (paths are relative to the config file):
{
  "report_title":     "Master Traceability Report",   # <title> and report heading
  "sidebar_title":    "Billing system -> services",   # optional line under the logo
  "sidebar_subtitle": "Default subtitle",             # optional; use "\\n" for a line break
  "footer":           "Client identity withheld.",    # optional footer sentence
  "use_cases": [
    {"id": "UC1", "label": "UC1", "subtitle": "optional per-use-case subtitle",
     "stories": "uc1/stories.json", "legacy": "uc1/legacy.json",
     "target": "uc1/target.json",   "ber": "uc1/ber.json"}
  ]
}
One use case => no switcher is shown; two or more => a tab per use case.
"""
import html, json, os, re, sys

KINDS = ("stories", "legacy", "target", "ber")


def script_safe(obj):
    # Compact JSON that cannot terminate the surrounding <script> element.
    s = json.dumps(obj, ensure_ascii=False)
    return s.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026") \
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    cfg_path, out_path = sys.argv[1], sys.argv[2]
    base = os.path.dirname(os.path.abspath(cfg_path))
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "assets")
    with open(cfg_path, encoding="utf-8") as f:
        cfg = json.load(f)
    ucs = cfg.get("use_cases") or []
    if not ucs:
        sys.exit("config: use_cases must be a non-empty list")

    blocks, seen, public_ucs = [], set(), []
    for uc in ucs:
        uid = str(uc.get("id", ""))
        if not re.fullmatch(r"[A-Za-z0-9_-]+", uid):
            sys.exit("config: use case id %r must match [A-Za-z0-9_-]+" % uid)
        if uid in seen:
            sys.exit("config: duplicate use case id %r" % uid)
        seen.add(uid)
        for kind in KINDS:
            if kind not in uc:
                sys.exit("config: use case %s is missing the %r payload path" % (uid, kind))
            p = os.path.join(base, uc[kind])
            with open(p, encoding="utf-8") as f:
                payload = json.load(f)
            blocks.append('<script type="application/json" id="data-%s-%s">%s</script>'
                          % (kind, uid, script_safe(payload)))
        public_ucs.append({"id": uid, "label": uc.get("label", uid), "subtitle": uc.get("subtitle", "")})

    public_cfg = {
        "report_title": cfg.get("report_title", "Master Traceability Report"),
        "sidebar_title": cfg.get("sidebar_title", ""),
        "sidebar_subtitle": cfg.get("sidebar_subtitle", ""),
        "use_cases": public_ucs,
    }
    with open(os.path.join(here, "template.html"), encoding="utf-8") as f:
        t = f.read()
    esc = lambda s: html.escape(str(s), quote=True)
    footer = cfg.get("footer", "")
    subs = {
        "{{REPORT_TITLE}}": esc(public_cfg["report_title"]),
        "{{SIDEBAR_TITLE}}": esc(public_cfg["sidebar_title"]),
        "{{SIDEBAR_SUBTITLE}}": esc(public_cfg["sidebar_subtitle"]),
        "{{FOOTER}}": esc(footer),
        "{{CONFIG_JSON}}": script_safe(public_cfg),
        "{{DATA_BLOCKS}}": "\n".join(blocks),
    }
    # Single pass so payload text containing a placeholder is never re-substituted.
    pat = re.compile("|".join(re.escape(k) for k in subs))
    out = pat.sub(lambda m: subs[m.group(0)], t)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(out)
    print("wrote %s (%d bytes, %d use case(s))" % (out_path, len(out.encode("utf-8")), len(public_ucs)))


if __name__ == "__main__":
    main()
