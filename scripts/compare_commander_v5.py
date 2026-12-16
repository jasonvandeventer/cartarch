"""Compare explicitly selected development decks without writes or network lookups.

Source DATABASE_URL from the isolated local configuration. Only cartarch_dev or
cartarch_test at 127.0.0.1:55432 is accepted. Use only synthetic or owner-authorized
imported lists. No assessment is persisted. JSON is written to stdout.
The verify workflow may explicitly opt into its exact isolated CI test endpoint.
"""

import argparse
import json
import os
import sys
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session


def validate_database_url(raw: str):
    try:
        url = make_url(raw)
        local_endpoint = url.port == 55432 and url.database in {"cartarch_dev", "cartarch_test"}
        # Opt-in belongs only to verify.yml's PostgreSQL test step. Neither a
        # generic CI marker nor TEST_DATABASE_URL alone authorizes another port.
        ci_test_endpoint = (
            os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("CARTARCH_COMPARISON_CI_TEST") == "1"
            and url.port == 5432
            and url.database == "cartarch_test"
            and url == make_url(os.environ.get("TEST_DATABASE_URL", ""))
        )
        valid = (
            url.get_backend_name() == "postgresql"
            and url.host == "127.0.0.1"
            and (local_endpoint or ci_test_endpoint)
            and not url.query
        )
    except Exception:
        valid = False
    if not valid:
        raise ValueError(
            "Only the isolated local development/test or explicitly scoped CI test endpoint is permitted"
        )
    return url


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", required=True, type=int)
    parser.add_argument("--deck-id", required=True, type=int, action="append")
    parser.add_argument(
        "--assessment-provenance",
        choices=("unspecified", "reconstructed_development", "synthetic"),
        default="unspecified",
        help="Explicit origin of saved legacy assessments; never inferred from deck identity.",
    )
    args = parser.parse_args()
    try:
        url = validate_database_url(os.environ.get("DATABASE_URL", ""))
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from app.brackets.comparison import compare_deck

    engine = create_engine(url)
    try:
        with engine.connect() as connection, connection.begin():
            connection.execute(text("SET TRANSACTION READ ONLY"))
            with Session(bind=connection, autoflush=False) as session:
                result = [
                    compare_deck(
                        session,
                        deck_id,
                        args.user_id,
                        assessment_provenance=args.assessment_provenance,
                    )
                    for deck_id in args.deck_id
                ]
        print(json.dumps(result, indent=2, default=str))
    except Exception as exc:
        raise SystemExit(
            f"Local comparison failed ({type(exc).__name__}); no assessment was saved."
        ) from None
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
