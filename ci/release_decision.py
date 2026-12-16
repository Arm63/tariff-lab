"""Decide whether a release may publish automatically or needs a person.

Code rules run first. An AI answer can only approve a change that the code
rules already allow, and missing or unclear evidence always means review.
"""
import argparse
import collections
import json
import os
import subprocess
import sys
import urllib.request
import uuid

AI_REVIEWABLE = frozenset({"frontend/index.html", "frontend/style.css", "frontend/app.js"})
PUBLISH_JOB = "Publish catalog"
WORKFLOW_FILE = "release.yml"

Decision = collections.namedtuple("Decision", "decision reason decided_by")


def review(reason):
    return Decision("review", reason, "code")


# --- Rules -----------------------------------------------------------------

def outside_ai_scope(changes):
    """Every path, including both sides of a rename, that the AI may not judge."""
    return sorted({path for _, paths in changes for path in paths if path not in AI_REVIEWABLE})


def validate_ai_answer(answer):
    if not isinstance(answer, dict):
        return None
    decision, reason = answer.get("decision"), answer.get("reason")
    if decision not in ("auto", "review") or not isinstance(reason, str) or not reason.strip():
        return None
    return decision, " ".join(reason.split())


def decide(baseline, changes, ai_answer=None):
    if baseline is None:
        return review("No trustworthy baseline: no earlier run of this workflow published the site.")
    if not changes:
        return review("No file changes since the last published commit.")
    blocked = outside_ai_scope(changes)
    if blocked:
        return review("Changes outside the UI files need a person: " + ", ".join(blocked))
    if ai_answer is None:
        return review("UI-only change, but no AI review answer is available.")
    valid = validate_ai_answer(ai_answer)
    if valid is None:
        return review("The AI answer was missing or invalid.")
    return Decision(valid[0], valid[1], "ai")


# --- Git -------------------------------------------------------------------

def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def is_ancestor(base, head, cwd=None):
    return subprocess.run(["git", "merge-base", "--is-ancestor", base, head],
                          cwd=cwd, capture_output=True).returncode == 0


def parse_name_status(output):
    """Turn `git diff --name-status -z` output into (status, paths) pairs."""
    tokens = output.split("\0")
    changes, i = [], 0
    while i < len(tokens) and tokens[i]:
        status = tokens[i]
        width = 2 if status[0] in "RC" else 1
        changes.append((status, tuple(tokens[i + 1:i + 1 + width])))
        i += 1 + width
    return changes


def changed_paths(base, head, cwd=None):
    return parse_name_status(git("diff", "--name-status", "-z", "-M", base, head, cwd=cwd))


# --- Run history -----------------------------------------------------------

def find_baseline(fetch, current_run_id):
    """Head commit of the newest main push whose Publish catalog job succeeded."""
    runs = fetch(f"actions/workflows/{WORKFLOW_FILE}/runs?branch=main&event=push&status=success&per_page=100")
    for run in runs["workflow_runs"]:
        if str(run["id"]) == str(current_run_id):
            continue
        jobs = fetch(f"actions/runs/{run['id']}/jobs?filter=all&per_page=100")["jobs"]
        if any(job["name"] == PUBLISH_JOB and job["conclusion"] == "success" for job in jobs):
            return run["head_sha"]
    return None


def github_fetch(repository, token):
    def fetch(path):
        request = urllib.request.Request(
            f"https://api.github.com/repos/{repository}/{path}",
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    return fetch


# --- Entry point -----------------------------------------------------------

def evaluate(candidate, fetch, current_run_id):
    """Return (baseline, changes, decision) for this candidate commit."""
    try:
        baseline = find_baseline(fetch, current_run_id)
    except Exception as error:  # any API problem means no trustworthy baseline
        return None, [], review(f"Could not read the workflow run history ({error}).")
    if baseline is None:
        return None, [], decide(None, [])
    try:
        if not is_ancestor(baseline, candidate):
            return baseline, [], review(f"Last published commit {baseline[:7]} is not an ancestor of the candidate.")
        changes = changed_paths(baseline, candidate)
    except subprocess.CalledProcessError as error:
        return baseline, [], review(f"Could not compare commits ({error.stderr.strip() or error}).")
    return baseline, changes, decide(baseline, changes)


def write_github_file(variable, text):
    path = os.environ.get(variable)
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(text)


def report(candidate, baseline, changes, result):
    delimiter = f"EOF_{uuid.uuid4().hex}"
    write_github_file("GITHUB_OUTPUT", "".join(
        f"{key}<<{delimiter}\n{value}\n{delimiter}\n"
        for key, value in (("decision", result.decision), ("reason", result.reason),
                           ("decided_by", result.decided_by), ("baseline", baseline or ""))
    ))
    rows = "\n".join(f"| `{status}` | {' → '.join(f'`{path}`' for path in paths)} |"
                     for status, paths in changes) or "| | _none_ |"
    summary = f"""## Release decision

| | |
|---|---|
| Last published commit | {f'`{baseline}`' if baseline else '_none found_'} |
| Candidate commit | `{candidate}` |
| Decision | **{result.decision}** |
| Decided by | {result.decided_by} |
| Reason | {result.reason} |

### Changed paths

| Status | Path |
|---|---|
{rows}
"""
    write_github_file("GITHUB_STEP_SUMMARY", summary)
    print(summary)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, help="commit SHA being released")
    args = parser.parse_args(argv)
    fetch = github_fetch(os.environ["GITHUB_REPOSITORY"], os.environ["GH_TOKEN"])
    baseline, changes, result = evaluate(args.candidate, fetch, os.environ.get("GITHUB_RUN_ID", ""))
    report(args.candidate, baseline, changes, result)


if __name__ == "__main__":
    sys.exit(main())
