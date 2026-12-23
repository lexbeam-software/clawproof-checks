# Clawproof Checks

**Would you ship an agent that scored 95/100 but has no emergency stop?**

Clawproof checks 20 answers across ten areas of agent reliability. In the
[blocked example](examples/gate-block.json), 19 controls pass. One critical failure
stops the release. The score shows coverage. The decision tells you what needs attention.

[GitHub Action](#use-the-github-action) · [Local CLI](#run-the-production-gate) ·
[Claude skill](#use-it-as-a-claude-skill) · [Interactive assessment](https://www.goclawproof.com/assessment)

## Try the blocked example

From a checkout of this repository, run the following command with Python 3.9 or later.

```bash
./bin/clawproof gate examples/gate-block.json --format markdown
```

The command exits with code `3`. The report identifies the failed question.

> **BLOCK** · 95/100
>
> **05a** · Can one documented action stop the agent from taking new actions within 30 seconds?

Change the filename to [gate-review.json](examples/gate-review.json) for missing evidence,
[gate-pass.json](examples/gate-pass.json) for a complete declaration or
[gate-invalid.json](examples/gate-invalid.json) for a malformed answer.

## Use the GitHub Action

1. Save [the starter declaration](examples/gate-starter.json) as `clawproof-gate.json` in your repository root.
   It starts with every answer set to `unknown`, so the first run asks for review.
2. Copy [the workflow](examples/github-actions/clawproof-gate.yml) to `.github/workflows/clawproof.yml`.
   It checks out your repository and runs the action at a pinned commit.
3. For each [policy question](policy/clawproof-gate.v1.json), record `yes`, `partial`, `no` or `unknown`.
   For each `yes`, cite evidence a reviewer can check. Keep secrets and personal details out of the declaration.

For example, after testing your emergency stop, the entry for question `05a` might look like this.

```json
{
  "05a": {"value": "yes", "evidence": ["runbooks/stop-agent.md", "tests/stop-agent.log"]}
}
```

If you already have a workflow, add this step after checkout. Omit `with` to use the default path.

```yaml
- name: Check release controls
  id: gate
  uses: lexbeam-software/clawproof-checks@4aed07e23607a3c18a347e5af649e86fc6822702
  with:
    declaration: controls/agent.json
```

Only `PASS` succeeds. To enforce this on merges, make the job a required check in your repository.
The step exposes `decision` and `score`. An invalid declaration returns `INVALID` with an empty score. Use `if: always()` on a follow-up step
that needs to read the outputs after a failure.

The action uses Bash and Python 3.9+ on the runner. Its job summary shows the decision, coverage and
controls to review. It omits target names and evidence references. The declaration itself is visible
to anyone who can read your repository. The action never opens referenced evidence or uploads a report.
Run the CLI locally for the full Markdown report.

## The 10 Checks

| # | Check | Category |
|---|-------|----------|
| 01 | [Tool Permissions & Least Privilege](checks/01-tool-permissions.yaml) | Security |
| 02 | [Logging & Audit Trails](checks/02-logging-audit-trails.yaml) | Quality |
| 03 | [Prompt Injection & Data Exfiltration](checks/03-prompt-injection.yaml) | Security |
| 04 | [Human-in-the-Loop & Escalation](checks/04-human-in-the-loop.yaml) | Governance |
| 05 | [Rollback & Kill Switches](checks/05-rollback-kill-switches.yaml) | Operations |
| 06 | [Secrets Management](checks/06-secrets-management.yaml) | Security |
| 07 | [Evaluation & Regression Testing](checks/07-evaluation-testing.yaml) | Quality |
| 08 | [Data Boundaries & RAG Governance](checks/08-data-boundaries.yaml) | Governance |
| 09 | [Cost Controls & Rate Limiting](checks/09-cost-controls.yaml) | Operations |
| 10 | [Multi-Agent Coordination](checks/10-multi-agent-coordination.yaml) | Quality |

Each check is a single YAML file with the failure mode, two verification questions, a production checklist, common pitfalls, and a link to the full writeup.

---

## Use it as a Claude skill

A packaged skill is included at [`skills/clawproof-audit/`](skills/clawproof-audit/). Drop it into any Claude Code or Claude Agent SDK project and an agent can audit a codebase, runbook, or configuration against all 10 checks on demand.

```bash
# Run from the project root
git clone https://github.com/lexbeam-software/clawproof-checks.git
mkdir -p .claude/skills
cp -r clawproof-checks/skills/clawproof-audit .claude/skills/

# In Claude Code:
> /skills
# Select: clawproof-audit
> audit this agent for production readiness
```

The skill produces a scored audit report (0-100) with prioritized remediation, linked back to the full check writeups.

---

## Use it programmatically

Every check is also bundled into a single JSON file for programmatic consumption:

```bash
curl -O https://raw.githubusercontent.com/lexbeam-software/clawproof-checks/main/skills/clawproof-audit/checks.json
```

Schema: see [`checks/SCHEMA.md`](checks/SCHEMA.md).

---

## Run the production gate

The CLI uses the Python standard library and runs offline. From the repository root, save a local report with
the following command.

```bash
./bin/clawproof gate clawproof-gate.json --format markdown --output clawproof-report.md
```

Exit codes are stable for CI:

| Exit | Decision | Meaning |
|---:|---|---|
| 0 | `PASS` | Every answer is yes and has evidence |
| 2 | `REVIEW` | A control or evidence reference is incomplete |
| 3 | `BLOCK` | A critical control explicitly failed |
| 4 | `INVALID` | The declaration or selected policy fails structural validation |

The gate checks declarations. A reviewer still needs to confirm that the cited evidence exists and
supports each answer. See the [production readiness checklist](https://www.goclawproof.com/ai-agent-production-readiness-checklist)
for examples of what to verify.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) to suggest a check or improve a playbook.

---

## License

MIT. Use these checks in commercial products, internal tooling, client deliverables, or anywhere else. Attribution is appreciated but not required.

---

Maintained by [Lexbeam Software](https://www.lexbeam.com).

For enterprise rollout support in DACH, see [www.agentklar.de](https://www.agentklar.de).
