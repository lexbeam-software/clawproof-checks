"""GitHub Actions adapter. Only policy text and derived results go to the runner."""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Python runs in isolated mode. Import the action copy, never the caller's checkout.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from clawproof_gate import DEFAULT_POLICY, InputError, evaluate, load_json


def declaration_path(workspace: Path, name: str) -> Path:
    relative = Path(name)
    if relative.is_absolute():
        raise InputError("Expected a relative declaration path")
    path = (workspace / relative).resolve()
    if not path.is_relative_to(workspace) or not path.is_file():
        raise InputError("Expected a declaration file inside the workspace")
    return path


def summarize(result: dict, policy: dict) -> str:
    lines = [
        f"## Clawproof · {result['decision']}",
        "",
        f"**Coverage** {result['score']}/{result['max_score']} · **Policy** {policy['version']}",
        "",
    ]
    for key, title in (("blockers", "Blocking controls"), ("review_items", "Needs review")):
        if result[key]:
            lines.extend([f"### {title}", ""])
            for finding in result[key]:
                qid = finding["question_id"]
                lines.append(f"- `{qid}` {policy['questions'][qid]} **{finding['reason']}**")
            lines.append("")
    lines.append("The gate checks declarations. Verify the cited evidence separately.")
    return "\n".join(lines)


def main() -> None:
    policy = load_json(DEFAULT_POLICY)
    workspace = Path(os.environ["GITHUB_WORKSPACE"]).resolve()
    try:
        path = declaration_path(workspace, os.environ["DECLARATION"])
        result = evaluate(load_json(path), policy)
    except (OSError, ValueError, RuntimeError):
        # Parse errors may include private paths, keys or values from the declaration.
        decision, score = "INVALID", ""
        summary = (
            "## Clawproof · INVALID\n\n"
            "Check the declaration path, JSON and policy version. "
            "Run `./bin/clawproof gate <declaration.json>` in a local Clawproof checkout for details."
        )
    else:
        decision, score = result["decision"], result["score"]
        summary = summarize(result, policy)

    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        print(f"decision={decision}\nscore={score}", file=output)
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as report:
        print(summary, file=report)


if __name__ == "__main__":
    main()
