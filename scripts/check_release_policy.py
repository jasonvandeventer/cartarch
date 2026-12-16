"""Fail closed before publication; changing the approved major requires owner review."""

import json
import os
import re
from pathlib import Path

POLICY = Path(__file__).resolve().parents[1] / ".github" / "release-policy.json"


def validate_release(ref_type: str, ref_name: str, policy: dict) -> None:
    major = policy.get("approved_major")
    if policy.get("schema_version") != 1 or type(major) is not int or major < 1:
        raise ValueError("Invalid release approval policy")
    match = re.fullmatch(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", ref_name)
    if ref_type != "tag" or not match:
        raise ValueError("Publication requires an existing canonical release tag")
    if int(match[1]) != major:
        raise ValueError("Major-version publication requires a separately reviewed policy change")


def main():
    try:
        validate_release(
            os.environ.get("GITHUB_REF_TYPE", ""),
            os.environ.get("GITHUB_REF_NAME", ""),
            json.loads(POLICY.read_text()),
        )
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from exc
    print(
        "Release tag matches the approved major; production environment approval is still required"
    )


if __name__ == "__main__":
    main()
