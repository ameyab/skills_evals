"""Reproduce the discovery and execution experiments in the reader's project."""
import hashlib
import json
import os
import random
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from braintrust import init_dataset

from skills_evals.runner import ROOT


def run_lab(command: str, *, smoke: bool = False) -> None:
    org = os.environ["BRAINTRUST_ORG_NAME"]
    project = os.environ["BRAINTRUST_DEFAULT_PROJECT"]
    project_id = os.environ["BRAINTRUST_PROJECT_ID"]
    run_id = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + "-" + uuid4().hex[:6]
    results = Path("lab-results", run_id).resolve()
    results.mkdir(parents=True)
    catalog = json.loads(subprocess.check_output([
        "bt", "functions", "list", "--project", project, "--org", org, "--type", "scorer", "--json"
    ]))
    judge = next((item for item in catalog if item["slug"] == "relationship-accuracy-v1"
                  and item["project_id"] == project_id), None)
    if not judge:
        raise RuntimeError("Publish relationship-accuracy-v1 in the selected project first")
    env = {**os.environ, "EVAL_CASE_IDS": "", "COMPARE_TO_EXPERIMENT": "",
           "RELATIONSHIP_SCORER_SLUG": judge["slug"], "RELATIONSHIP_SCORER_VERSION": judge["_xact_id"],
           "CODEX_SANDBOX": "read-only"}

    def experiment(label, revision, trials=1, baseline=""):
        name = f"meeting-{run_id}-{label}"
        report = results / f"{label}.json"
        subprocess.run([sys.executable, "-m", "skills_evals.eval"], env={
            **env, "BRAINTRUST_EXPERIMENT_NAME": name, "COMPARE_TO_EXPERIMENT": baseline,
            "SKILLS_DIR": "skill_versions/baseline-v1" if revision == "baseline" else "skills",
            "SKILLS_REVISION": revision, "MEETING_LAB_TRIALS": str(trials),
            "MEETING_LAB_REPORT": str(report),
            "SKILL_ACTIVATION_MODE": "discovery" if command == "discover" else "injected",
        }, check=True)
        saved = json.loads(report.read_text())
        print(saved["url"], flush=True)
        return saved

    def dataset(path, label):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        name = f"meeting-lab-{label}-{digest[:12]}"
        env.update(CODEX_EVAL_DATASET=str(path), BRAINTRUST_DATASET_NAME=name)
        subprocess.run([sys.executable, "-m", "skills_evals.bootstrap_dataset"], env=env, check=True)
        source = [json.loads(line) for line in path.read_text().splitlines()]
        expected_rows = {row["id"]: ({**row["input"], "_case_id": row["id"]}, row["expected"]) for row in source}
        # A flushed insert can take a moment to reach the dataset read endpoint.
        deadline = time.monotonic() + 45
        while True:
            hosted = init_dataset(project=project, project_id=project_id, org_name=org, name=name)
            if {row["id"]: (row["input"], row["expected"]) for row in hosted.fetch()} == expected_rows:
                env["MEETING_LAB_DATASET_VERSION"] = hosted.version
                return
            if time.monotonic() >= deadline:
                raise RuntimeError(f"Hosted dataset does not match {path.name}")
            time.sleep(1)

    if command == "discover":
        dataset(ROOT / "data/activation.jsonl", "discovery")
        report = experiment("discovery", "candidate")
        for row in report["rows"]:
            print(row["case_id"], row["scores"], row["metadata"]["selection"])
    else:
        development = results / "development.jsonl"
        cases = [json.loads(line) for line in (ROOT / "data/demo.jsonl").read_text().splitlines()]
        with development.open("w") as out:
            for case in cases:
                if case["input"]["skill"] == "meeting-actions" and (not smoke or case["id"] == "meeting-002"):
                    print(json.dumps(case), file=out)
        dataset(development, "development")
        trials = 1 if smoke else 3
        base = experiment("baseline", "baseline", trials)
        experiment("candidate", "candidate", trials, base["experiment"])
        if not smoke:
            dataset(ROOT / "data/meeting-reserved.jsonl", "reserved")
            base = experiment("reserved-baseline", "baseline")
            candidate = experiment("reserved-candidate", "candidate", baseline=base["experiment"])
            answers = [(r["experiment"], r["rows"][0]["output"]) for r in (base, candidate)]
            random.SystemRandom().shuffle(answers)
            packet = {"notes": base["rows"][0]["source"],
                      "outputs": {k: a[1] for k, a in zip("AB", answers)}}
            (results / "blind-review.json").write_text(json.dumps(packet, indent=2))
            (results / "review-key.json").write_text(json.dumps(dict(zip("AB", (a[0] for a in answers))), indent=2))
    print(f"Local evidence: {results}")
