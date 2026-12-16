"""Publication cannot bypass an explicit major policy through manual dispatch."""

import json
from pathlib import Path

import pytest
import yaml

from scripts.check_release_policy import validate_release


@pytest.mark.parametrize("tag", ["v4.20.15", "v4.21.0", "v4.999.1"])
def test_patch_minor_in_approved_major(tag):
    validate_release("tag", tag, {"schema_version": 1, "approved_major": 4})


@pytest.mark.parametrize(
    "ref_type,tag",
    [
        ("branch", "main"),
        ("branch", "v4.20.15"),
        ("tag", "v5.0.0"),
        ("tag", "v4.20.15-rc1"),
        ("tag", "v04.20.15"),
        ("tag", "v4.20.15\n"),
        ("", ""),
    ],
)
def test_publication_rejects_unapproved_or_nonrelease_ref(ref_type, tag):
    with pytest.raises(ValueError):
        validate_release(ref_type, tag, {"schema_version": 1, "approved_major": 4})


def test_reviewed_v5_policy_allows_only_major_five():
    policy = json.loads(Path(".github/release-policy.json").read_text())
    assert policy == {"schema_version": 1, "approved_major": 5}
    validate_release("tag", "v5.0.0", policy)
    for tag in ("v4.20.15", "v6.0.0"):
        with pytest.raises(ValueError):
            validate_release("tag", tag, policy)
    with pytest.raises(ValueError):
        validate_release("tag", "v4.20.15", {"schema_version": 1, "approved_major": True})


def test_publish_gate_precedes_registry_credentials_and_push():
    workflow = yaml.safe_load(Path(".github/workflows/publish.yml").read_text())
    jobs = workflow["jobs"]
    assert "release-record-guard" in jobs["build-and-push"]["needs"]
    assert jobs["build-and-push"]["environment"] == "production-publication"
    steps = jobs["release-record-guard"]["steps"]
    assert steps[1]["run"] == "python3 scripts/check_release_policy.py"
    assert jobs["verify-deploy"]["needs"] == "post-ship"
    assert jobs["post-ship"]["needs"] == "build-and-push"
