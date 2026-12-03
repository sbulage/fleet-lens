"""Glue: issue + docs index -> everything the CLI and the UI show."""

from . import components, issue as issue_mod, yamlgen


def build_result(index, issue_data):
    kind, reason = issue_mod.classify(issue_data)
    comps = components.match(issue_data, index)
    tabs = yamlgen.all_tabs(index, issue_data, comps)
    return {"issue": {k: issue_data.get(k) for k in ("repo", "number", "title", "url", "labels")},
            "type": kind, "type_reason": reason, "components": comps,
            "tabs": tabs, "preselected": yamlgen.preselect(tabs, comps)}
