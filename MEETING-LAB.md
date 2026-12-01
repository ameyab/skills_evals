# Evaluate a meeting skill in your own project

This lab asks two questions. Given several installed skills and an ordinary request, which skill did Codex visibly use? When given the meeting skill directly, does a revision preserve the owners and deadlines in the original notes?

## Set up once

Use Python 3.13+, uv, an authenticated Codex CLI and the Braintrust CLI. Choose an empty Braintrust project in an organization with provider access to the relationship judge's model (default `gpt-5-mini`). Export its name, ID, organization name, and a Braintrust API key with permission to create datasets, publish scorers, and log experiments. The Codex model defaults to `gpt-6-luna`; set `CODEX_MODEL` to an accessible model before running either command. If your organization uses a different judge model, export its gateway ID as `CODEX_JUDGE_MODEL` **before publishing the scorer**.

From the repository root:

```sh
export BRAINTRUST_ORG_NAME="your-org"
export BRAINTRUST_DEFAULT_PROJECT="your-project"
export BRAINTRUST_PROJECT_ID="your-project-uuid"
# Set BRAINTRUST_API_KEY using your usual credential manager.
uv sync --locked
(cd src && bt functions push --if-exists error --language python \
  --runner ../.venv/bin/python --requirements ../scorer-requirements.txt \
  skills_evals/publish_scorers.py)
```

## Run the lab

```sh
uv run --locked skills-evals discover
uv run --locked skills-evals compare
```

**Discover** installs the three complete skill folders in a temporary fixture. The prompt never names a skill. Open the experiment and inspect the meeting request, customer reply, and arithmetic control. Each row includes a selection grade and evidence in its metadata. A successful tool read returning the installed skill text identifies the observed skill. For the arithmetic control, a direct, completed answer with no visible tool use passes. A missing read on a positive case stays ungraded. These observations cover the local demo skills and the events emitted by your Codex version.

**Compare** injects the baseline and candidate meeting instructions into fresh Codex sessions. The model sees the task and local meeting notes. The scorer alone receives the expected relationships. The command runs three trials on each of three development meetings per revision, then one run per revision on a separately reserved fixture (20 executions total). Each pair shares a hosted dataset version and relationship-judge version. You can run an optional `compare --smoke` on one development meeting first.

Open the candidate experiment alongside its baseline. In `meeting-002`, read the sentence assigning the status-page copy to Operations, then check the owner in each output. In `meeting-001`, check whether Marco received a deadline the notes never gave him. In both, check whether the suggested dashboard became a commitment. Relationship accuracy gives zero to an empty meeting answer or a recognized request for the supplied notes. This check covers common refusal wording. Mechanical format is a separate presentation score. Report differences by case and trial, even when both revisions succeed or the candidate regresses.

Each invocation prints experiment links and writes local evidence under `lab-results/<run-id>/`. The JSON reports include notes, answers, grades, skill hashes, model, CLI, dataset and judge versions, imported trace identifiers, Codex token counts when available, and elapsed Codex time. The comparison also writes `blind-review.json` to share with the reviewer, and a separate `review-key.json` to open after grading. Compare each answer with the meeting notes before looking at revision names. The reserved fixture is useful as a holdout only until you use its results to change the skill.

All fixtures are synthetic. Each run starts its own experiment and reuses a content-addressed dataset in the selected project. Full Codex session imports are attached to the experiment rows. Inspect a row's trace to see the source file read, answer, and scorer outcome.
