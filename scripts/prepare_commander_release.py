"""Render an OFFLINE GitOps proposal; never deploy, publish, or contact a cluster.

Reads only named non-secret manifests from an exact local GitOps revision. The
output is a review bundle, not a production-ready image attestation. Registry
manifest digests must be supplied after a separately authorized publication.
"""

import argparse
import copy
import json
import re
import subprocess
from pathlib import Path

import yaml

REPOSITORY = "ghcr.io/jasonvandeventer/cartarch"
BASE = Path("clusters/talos/manifests/cartarch")
APP = Path("clusters/talos/argocd/apps/cartarch.yaml")
UPDATER = Path("clusters/talos/argocd/image-updaters/cartarch.yaml")
HEAD = "f5c0c20261214"
ROLES = ("application", "migrator", "scheduled")


def validate_lock(lock):
    if lock.get("schema_version") != 1:
        raise ValueError("Unsupported release-lock format")
    if lock.get("active") is not False:
        raise ValueError("Initial release/rollback proposals must leave activation disabled")
    major = lock.get("approved_major")
    if type(major) is not int or major not in (4, 5):
        raise ValueError("An explicit supported major is required")
    if not re.fullmatch(r"[0-9a-f]{40}", lock.get("gitops_commit", "")):
        raise ValueError("Exact GitOps source commit required")
    if lock.get("migrator_revision") != HEAD:
        raise ValueError("Expanded-schema rollback requires the compatible v5 migrator")
    for role in ROLES:
        artifact = lock.get(role, {})
        if not re.fullmatch(
            re.escape(REPOSITORY) + r"@sha256:[0-9a-f]{64}", artifact.get("image", "")
        ):
            raise ValueError(f"{role}: immutable registry manifest digest required")
        version = re.fullmatch(r"v?(\d+)\.\d+\.\d+", artifact.get("version", ""))
        if not version or not re.fullmatch(r"[0-9a-f]{40}", artifact.get("commit", "")):
            raise ValueError(f"{role}: exact version and source commit required")
        if role == "application" and int(version[1]) != major:
            raise ValueError("Application major differs from the explicit promotion policy")
        if role == "migrator" and int(version[1]) != 5:
            raise ValueError("Do not select the old application as the expanded-schema migrator")
        if artifact["image"].split(":")[-1] in {"0" * 64, "1" * 64, "2" * 64, "3" * 64}:
            raise ValueError("Placeholder digests are not release pins")


def proposal(documents, lock):
    validate_lock(lock)
    docs = copy.deepcopy(documents)
    deployment = docs["deployment.yaml"]["spec"]["template"]["spec"]["containers"][0]
    migration = docs["migrate-job.yaml"]["spec"]["template"]["spec"]["containers"][0]
    cron = docs["cronjob.yaml"]
    scheduled = cron["spec"]["jobTemplate"]["spec"]["template"]["spec"]["containers"][0]
    for role, container in zip(ROLES, (deployment, migration, scheduled), strict=True):
        container["image"] = f"cartarch-{role}"
    deployment["env"] = [
        env for env in deployment.get("env", []) if not env["name"].startswith("COMMANDER_V5_")
    ] + [
        {"name": "COMMANDER_V5_ACTIVE", "value": "false"},
        {"name": "COMMANDER_V5_SHADOW", "value": "false"},
    ]
    cron["spec"]["suspend"] = True
    docs["kustomization.yaml"]["images"] = [
        {
            "name": f"cartarch-{role}",
            "newName": REPOSITORY,
            "digest": lock[role]["image"].split("@", 1)[1],
        }
        for role in ROLES
    ]
    updater = docs["updater"]["spec"]
    updater["writeBackConfig"]["gitConfig"]["branch"] = "main:cartarch-image-candidates"
    image = updater["applicationRefs"][0]["images"][0]
    image["imageName"] = f"{REPOSITORY}:{lock['approved_major']}.x"
    image["manifestTargets"]["kustomize"]["name"] = "cartarch-application"
    # Candidate writeback must never be the branch consumed by the application.
    if docs["application"]["spec"]["source"]["targetRevision"] == "cartarch-image-candidates":
        raise ValueError("Updater candidate branch cannot be deployment-tracked")
    return docs


def validate_rendered(text, lock):
    validate_lock(lock)
    rendered = [doc for doc in yaml.safe_load_all(text) if doc]

    def images(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if key == "image":
                    yield child
                else:
                    yield from images(child)
        elif isinstance(value, list):
            for child in value:
                yield from images(child)

    if sorted(images(rendered)) != sorted(lock[role]["image"] for role in ROLES):
        raise ValueError("Unreviewed additional or substituted workload image")
    docs = {doc["kind"]: doc for doc in rendered}
    containers = (
        docs["Deployment"]["spec"]["template"]["spec"]["containers"],
        docs["Job"]["spec"]["template"]["spec"]["containers"],
        docs["CronJob"]["spec"]["jobTemplate"]["spec"]["template"]["spec"]["containers"],
    )
    for role, items in zip(ROLES, containers, strict=True):
        if len(items) != 1 or items[0]["image"] != lock[role]["image"]:
            raise ValueError(f"Unexpected rendered {role} image")
    env = {v["name"]: v.get("value") for v in containers[0][0]["env"]}
    if env.get("COMMANDER_V5_ACTIVE") != "false" or env.get("COMMANDER_V5_SHADOW") != "false":
        raise ValueError("Rendered activation must remain disabled")
    if docs["CronJob"]["spec"].get("suspend") is not True:
        raise ValueError("Scheduled writes must remain suspended during rollout/rollback")
    if docs["Job"]["metadata"]["annotations"].get("argocd.argoproj.io/hook") != "PreSync":
        raise ValueError("Migration ordering changed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gitops", type=Path, required=True)
    parser.add_argument("--lock", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.resolve().is_relative_to(args.gitops.resolve()):
        raise SystemExit("Output must be outside the source GitOps checkout")
    lock = json.loads(args.lock.read_text())
    validate_lock(lock)
    revision = subprocess.check_output(
        ["git", "-C", str(args.gitops), "rev-parse", "HEAD"], text=True
    ).strip()
    if revision != lock["gitops_commit"]:
        raise SystemExit("GitOps source revision differs from reviewed lock")
    paths = [
        BASE / name
        for name in (
            "deployment.yaml",
            "migrate-job.yaml",
            "cronjob.yaml",
            "kustomization.yaml",
            "service.yaml",
        )
    ]
    paths += [APP, UPDATER]
    documents = {}
    originals = {}
    for path in paths:
        # Read committed blobs, not potentially modified working files or secrets.
        raw = subprocess.check_output(["git", "-C", str(args.gitops), "show", f"{revision}:{path}"])
        originals[path] = raw.decode()
        key = "application" if path == APP else "updater" if path == UPDATER else path.name
        documents[key] = yaml.safe_load(raw)
    if set(documents["kustomization.yaml"].get("resources", [])) != {
        "cartarch-secrets.sealedsecret.yaml",
        "deployment.yaml",
        "service.yaml",
        "migrate-job.yaml",
        "cronjob.yaml",
    }:
        raise SystemExit("Unreviewed Kustomize resource; remote resources are not permitted")
    result = proposal(documents, lock)
    args.output.mkdir(parents=True, exist_ok=False)
    for path in paths:
        key = "application" if path == APP else "updater" if path == UPDATER else path.name
        target = args.output / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(yaml.safe_dump(result[key], sort_keys=False))
    # This resource is render-only. Production keeps its existing sealed secret,
    # whose contents this tool never reads. Do not copy this stub to GitOps.
    (args.output / BASE / "cartarch-secrets.sealedsecret.yaml").write_text(
        "apiVersion: v1\nkind: Secret\nmetadata:\n  name: cartarch-render-only\n"
    )
    rendered = subprocess.check_output(["kustomize", "build", str(args.output / BASE)], text=True)
    validate_rendered(rendered, lock)
    (args.output / "rendered.yaml").write_text(rendered)
    # The old .argocd-source-cartarch.yaml must be removed in the reviewed change:
    # its common-image/tag override must not regain authority over independent pins.
    import difflib

    patch = ""
    for path in paths:
        new = (args.output / path).read_text()
        patch += "".join(
            difflib.unified_diff(
                originals[path].splitlines(True),
                new.splitlines(True),
                fromfile=f"a/{path}",
                tofile=f"b/{path}",
            )
        )
    old_override = BASE / ".argocd-source-cartarch.yaml"
    old = subprocess.check_output(
        ["git", "-C", str(args.gitops), "show", f"{revision}:{old_override}"], text=True
    )
    patch += "".join(
        difflib.unified_diff(
            old.splitlines(True), [], fromfile=f"a/{old_override}", tofile="/dev/null"
        )
    )
    (args.output / "proposal.patch").write_text(patch)
    print("PASS offline proposal render; no deployment, publication or approval performed")


if __name__ == "__main__":
    main()
