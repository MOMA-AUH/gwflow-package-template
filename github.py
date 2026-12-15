"""Audit a MOMA-AUH package. With --apply, bootstrap missing protections."""

import argparse
import base64
import json
import re
import subprocess
from pathlib import Path

from new import package_name

POLICY = Path(__file__).resolve().parent / "policy"
ENV = "environments/anaconda-release"
DEPLOYMENTS = ENV + "/deployment-branch-policies"


def policy(name):
    return json.loads((POLICY / f"{name}.json").read_text())


def api(repo, path="", method="GET", body=None):
    command = ["gh", "api", "--hostname", "github.com", "--method", method,
               f"repos/MOMA-AUH/{repo}" + ("/" + path if path else "")]
    if body is not None:
        command.extend(["--input", "-"])
    result = subprocess.run(command, input=json.dumps(body) if body is not None else None,
                            stdout=subprocess.PIPE, text=True, check=True)
    return json.loads(result.stdout) if result.stdout else None


def covers(actual, expected):
    """Allow extra API fields and additional rules, never extra bypasses or ref patterns."""
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(covers(actual.get(k), v) for k, v in expected.items())
    return actual == expected


def protects(actual, expected):
    header = {k: v for k, v in expected.items() if k not in ("name", "rules")}
    if not covers(actual, header):
        return False
    rules = {rule["type"]: rule for rule in actual["rules"]}
    for rule in expected["rules"]:
        current = rules.get(rule["type"], {})
        params = current.get("parameters", {})
        if rule["type"] == "pull_request":
            # Additional review requirements are compatible with the minimum.
            required = rule["parameters"]
            if (params.get("allowed_merge_methods") != required["allowed_merge_methods"]
                    or params.get("required_approving_review_count", -1) < required["required_approving_review_count"]
                    or any(v is True and not params.get(k) for k, v in required.items())):
                return False
        elif rule["type"] == "required_status_checks":
            required = rule["parameters"].copy()
            checks = required.pop("required_status_checks")
            if not covers(params, required) or not all(
                any(covers(row, check) for row in params.get("required_status_checks", []))
                for check in checks
            ):
                return False
        elif not covers(current, rule):
            return False
    return True


def plan(repo):
    changes, conflicts = [], []
    info = api(repo)
    if info["default_branch"] != "master":
        conflicts.append("Expected master as the default branch. Review branch names before applying.")
    if not api(repo, "actions/permissions")["enabled"]:
        conflicts.append("GitHub Actions is disabled.")
    for name, path, method, current in (
        ("repository", "", "PATCH", info),
        ("workflow", "actions/permissions/workflow", "PUT", api(repo, "actions/permissions/workflow")),
    ):
        diff = {k: v for k, v in policy(name).items() if current.get(k) != v}
        if diff:
            changes.append((method, path, policy(name) if method == "PUT" else diff))

    # GitHub replaces the full topic list on PUT. Keep package-specific topics.
    topics = api(repo, "topics")["names"]
    missing = [name for name in policy("topics")["names"] if name not in topics]
    if missing:
        changes.append(("PUT", "topics", {"names": topics + missing}))

    summaries = api(repo, "rulesets?includes_parents=false&per_page=100")
    if len(summaries) >= 100:
        conflicts.append("Review repository rulesets manually. The list may be incomplete.")
    rulesets = [api(repo, f"rulesets/{row['id']}") for row in summaries if row["target"] in ("branch", "tag")]
    for name in ("branch", "tag"):
        expected = policy(name)
        if any(protects(row, expected) for row in rulesets):
            continue
        if any(row["name"] == expected["name"] for row in rulesets):
            conflicts.append(f"Review differing ruleset {expected['name']!r}. Existing rules are never replaced.")
        else:
            changes.append(("POST", "rulesets", expected))

    environments = api(repo, "environments?per_page=100")
    if environments["total_count"] > len(environments["environments"]):
        conflicts.append("The environment list is incomplete.")
    existing = next((row for row in environments["environments"]
                     if row["name"].lower() == "anaconda-release"), None)
    if existing is None:
        changes.extend([("PUT", ENV, policy("environment")), ("POST", DEPLOYMENTS, policy("deployment"))])
    elif not covers(existing, policy("environment")):
        conflicts.append("Review existing anaconda-release deployment restrictions.")
    else:
        response = api(repo, DEPLOYMENTS)
        if response["total_count"] == 0:
            changes.append(("POST", DEPLOYMENTS, policy("deployment")))
        elif response["total_count"] != 1 or not covers(response["branch_policies"][0], policy("deployment")):
            conflicts.append("Expected exactly one deployment policy allowing v* tags only.")

    ci = api(repo, "contents/.github/workflows/ci.yml")
    status = next(r for r in policy("branch")["rules"] if r["type"] == "required_status_checks")
    gate = status["parameters"]["required_status_checks"][0]["context"]
    if not re.search(r"^  " + re.escape(gate) + r": *$", base64.b64decode(ci["content"]).decode(), re.M):
        conflicts.append(f"Missing job {gate} in ci.yml. Merge the CI change first.")
    return changes, conflicts


def run(repo, apply=False):
    changes, conflicts = plan(repo)
    for method, path, body in changes:
        print(method, path or "repository", json.dumps(body, sort_keys=True))
    for problem in conflicts:
        print("BLOCKED", problem)
    if conflicts:
        return 2
    if not changes:
        print(f"MOMA-AUH/{repo} meets the repository baseline.")
        return 0
    if not apply:
        return 1
    for method, path, body in changes:
        api(repo, path, method, body)
    return run(repo)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", type=package_name)
    parser.add_argument("--apply", action="store_true", help="Write the displayed policy and audit again")
    args = parser.parse_args()
    try:
        raise SystemExit(run(args.name, args.apply))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"GitHub request failed. Recheck before retrying. {error}\n")
