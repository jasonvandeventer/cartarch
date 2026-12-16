"""Release proposals isolate image roles, major selection and activation."""

import copy
import hashlib
from pathlib import Path

import pytest
import yaml

from scripts.prepare_commander_release import (
    HEAD,
    REPOSITORY,
    proposal,
    validate_lock,
    validate_rendered,
)

FIXTURES = Path(__file__).parent / "fixtures" / "release-gitops"


@pytest.fixture
def lock():
    result = {
        "schema_version": 1,
        "active": False,
        "approved_major": 5,
        "gitops_commit": "a" * 40,
        "migrator_revision": HEAD,
    }
    for role in ("application", "migrator", "scheduled"):
        result[role] = {
            "version": "5.0.0",
            "commit": "b" * 40,
            "image": REPOSITORY + "@sha256:" + hashlib.sha256(role.encode()).hexdigest(),
        }
    return result


@pytest.fixture
def documents():
    result = {p.name: yaml.safe_load(p.read_text()) for p in FIXTURES.glob("*.yaml")}
    result["application"] = result.pop("application.yaml")
    result["updater"] = result.pop("updater.yaml")
    return result


def test_binary_rollback_changes_only_application_pin_and_major_policy(documents, lock):
    initial = proposal(documents, lock)
    rollback_lock = copy.deepcopy(lock)
    rollback_lock["approved_major"] = 4
    rollback_lock["application"]["version"] = "4.20.15"
    rollback_lock["application"]["image"] = (
        REPOSITORY + "@sha256:" + hashlib.sha256(b"rollback").hexdigest()
    )
    rollback = proposal(documents, rollback_lock)
    assert initial["migrate-job.yaml"] == rollback["migrate-job.yaml"]
    assert initial["cronjob.yaml"] == rollback["cronjob.yaml"]
    assert (
        initial["kustomization.yaml"]["images"][1:] == rollback["kustomization.yaml"]["images"][1:]
    )
    assert initial["kustomization.yaml"]["images"][0] != rollback["kustomization.yaml"]["images"][0]
    assert rollback["updater"]["spec"]["applicationRefs"][0]["images"][0]["imageName"].endswith(
        ":4.x"
    )
    assert (
        rollback["updater"]["spec"]["writeBackConfig"]["gitConfig"]["branch"]
        == "main:cartarch-image-candidates"
    )
    assert rollback["application"]["spec"]["source"]["targetRevision"] == "main"
    assert documents["deployment.yaml"]["spec"]["template"]["spec"]["containers"][0][
        "image"
    ].endswith(":v4.0.0")


@pytest.mark.parametrize("role", ["application", "migrator", "scheduled"])
@pytest.mark.parametrize(
    "reference",
    [
        REPOSITORY + ":v5.0.0",
        "remote.invalid/image@sha256:" + "a" * 64,
        REPOSITORY + "@sha256:" + "0" * 64,
    ],
)
def test_reject_mutable_unauthorized_or_placeholder_pins(lock, role, reference):
    lock[role]["image"] = reference
    with pytest.raises(ValueError):
        validate_lock(lock)


@pytest.mark.parametrize(
    "field,value",
    [
        ("active", True),
        ("approved_major", 4),
        ("gitops_commit", "main"),
        ("migrator_revision", "6b8e75cf3da3"),
    ],
)
def test_reject_unsafe_release_selection(lock, field, value):
    lock[field] = value
    with pytest.raises(ValueError):
        validate_lock(lock)


def test_reject_old_binary_as_migrator(lock):
    lock["migrator"]["version"] = "4.20.15"
    with pytest.raises(ValueError, match="old application"):
        validate_lock(lock)


def test_reject_writeback_to_deployed_branch(documents, lock):
    documents["application"]["spec"]["source"]["targetRevision"] = "cartarch-image-candidates"
    with pytest.raises(ValueError, match="deployment-tracked"):
        proposal(documents, lock)


@pytest.mark.parametrize(
    "tamper",
    [None, "application", "migrator", "scheduled", "activation", "schedule", "ordering", "extra"],
)
def test_rendered_contract_rejects_role_or_safety_changes(documents, lock, tamper):
    # Independent concrete rendered-document assertions; real Kustomize rendering
    # of the committed GitOps source is also an explicit local acceptance gate.
    docs = proposal(documents, lock)
    deploy = docs["deployment.yaml"]["spec"]["template"]["spec"]["containers"][0]
    migrate = docs["migrate-job.yaml"]["spec"]["template"]["spec"]["containers"][0]
    cron = docs["cronjob.yaml"]["spec"]["jobTemplate"]["spec"]["template"]["spec"]["containers"][0]
    for role, item in zip(
        ("application", "migrator", "scheduled"), (deploy, migrate, cron), strict=True
    ):
        item["image"] = lock[role]["image"]
        if tamper == role:
            item["image"] = REPOSITORY + ":v4.20.14"
    if tamper == "extra":
        docs["deployment.yaml"]["spec"]["template"]["spec"]["initContainers"] = [
            {"name": "old-migrator", "image": REPOSITORY + ":v4.20.14"}
        ]
    if tamper == "activation":
        deploy["env"].append({"name": "COMMANDER_V5_ACTIVE", "value": "true"})
    if tamper == "schedule":
        docs["cronjob.yaml"]["spec"]["suspend"] = False
    if tamper == "ordering":
        docs["migrate-job.yaml"]["metadata"]["annotations"]["argocd.argoproj.io/hook"] = "PostSync"
    rendered = yaml.safe_dump_all(
        [docs[name] for name in ("deployment.yaml", "migrate-job.yaml", "cronjob.yaml")]
    )
    if tamper:
        with pytest.raises(ValueError):
            validate_rendered(rendered, lock)
    else:
        validate_rendered(rendered, lock)
