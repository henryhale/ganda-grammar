"""MkDocs hook: replaces <!-- RULES --> with a table built from ganda_grammar.RULES."""
import ganda_grammar as gg


def on_page_markdown(markdown, **kwargs):
    if "<!-- RULES -->" not in markdown:
        return markdown
    rows = ["| Rule | Name | Category | Severity | What it corrects | Source |", "|---|---|---|---|---|---|"]
    for rule, r in gg.RULES.items():
        rows.append(f"| `{rule}` | {r.name} | {r.category} | {r.severity} | {r.description} | {r.source} |"
                    .replace("\n", " "))
    return markdown.replace("<!-- RULES -->", "\n".join(rows))
