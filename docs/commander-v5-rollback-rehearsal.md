# DEV-012: actual v4 rollback and upgrade rehearsal

Rehearsed locally on 2026-12-15. This is evidence for DEV-013 release acceptance,
**not approval for production activation**. No production infrastructure, private
owner decklists, registry publication or live GitOps configuration was accessed.

## Result and limits

| Recovery path | Observed result | Release requirement |
| --- | --- | --- |
| V5 presentation rollback | Passed: current binary in legacy mode retains v5 records | Restart with `COMMANDER_V5_ACTIVE=false`; optional shadow mode is independent |
| Exact v4.20.14 application on expanded schema | Most operations passed; account deletion with owned active/retired decks failed | Restricted rollback only: defer account deletion, use reversible deactivation; unchanged v4 is not fully rollback-safe |
| Old v4 PreSync migrator on expanded schema | Failed, exit 255: unknown revision `f5c0c20261214` | Independently pin the validated v5 migrator during binary rollback; do not run old `upgrade head`, downgrade or restamp |
| Return to corrected v5 | Passed in both presentation modes; legitimate rollback writes retained | Run compatible migrator first; allow incompatible combo evidence to refresh |
| Backup restore | Actual v4 baseline restored into separate PostgreSQL instance; every logical row matched | Disaster recovery requires a separately approved recovery point and reconciliation of later writes |

**Unrestricted actual-v4 rollback readiness is not claimed.** DEV-013 may review
these results, but release acceptance must resolve the independent migrator pin and
the account-deletion restriction. Alternatives are an explicitly accepted restricted
rollback procedure or a separately built and rehearsed compatible rollback release.
A current binary with the flag off does not substitute for either.

## Prerequisite, isolation and provenance

CI #1244, run `49603242994`, was independently checked: all three jobs succeeded
for `9150a99a13db53c02bb894711da63bf3b59da60c`. The authorized branch remained
`feat/commander-brackets-v5`; pinned Ruff is 0.15.15 and `.githooks` remained enabled.

Run identifier `50518c18bc` used an internal Docker network
`cartarch-dev012-50518c18bc`, three new named volumes and three independently
credentialed PostgreSQL 18 instances. Each target was checked by immutable container
ID, run label, exact network, volume and loopback port before database operations.
Database name was `cartarch_rehearsal`, never `cartarch_dev` or `cartarch_test`.

| Instance/container prefix | Loopback port | Purpose |
| --- | --- | --- |
| `cartarch-dev012-primary-50518c18bc` | 55440 | Actual v4 baseline → v5 → actual v4 → corrected v5 |
| `cartarch-dev012-restore-50518c18bc` | 55441 | Restore proof, original-schema defect reproduction, migration failure/retry |
| `cartarch-dev012-fresh-50518c18bc` | 55442 | Clean v5 migration chain and application operations |
| `cartarch-dev012-app-50518c18bc` | 18082 | One actual application image at a time |

The internal network and dead loopback HTTP proxies prevented external integration
traffic. Requests to the published application port were not reachable through this
internal network configuration; real HTTP probes instead ran inside each container
against `127.0.0.1:8000`. Default application entrypoints/lifespan were retained.
Spellbook worker success/failure responses were explicitly mocked in a separate
service harness. This does not validate external integration availability.

| Artifact | Exact source | Local image ID |
| --- | --- | --- |
| Actual v4.20.14 | `9eaf19f2784aac4a999abbd4d937d8236d7febdf` | `sha256:11ec0526d69c93a3c5831aae0dbcfaa73c3e71c48e96f7d6927b618e8030f588` |
| Starting v5 candidate | `9150a99a13db53c02bb894711da63bf3b59da60c` | `sha256:6fd278a41d9e55f4363d9367d959001140ba8af98f32f0b318ff38d1758951e2` |
| Corrected v5 candidate | Same base plus the two application fixes in this checkpoint | `sha256:32c55495d86135736bca5641f7203eda8ea0d9f97193ef5ed63379f4c0568715` |

The corrected image's exact `git diff -- app` SHA-256 is
`40c6d999ea3e15bd663b1a5dd9a533076fe16df8e94ba211a91fa8e7681f22a8`, also recorded in
its `cartarch.dev012.patch` label. The source commit is recorded in the OCI revision
label. Tests/documentation do not change its application bytes. V4 was built from
`git archive` of its exact release commit, without application modifications.
These are local builds, **not a claim of identity with previously published images**:
the Dockerfile's base image and dependency ranges are not fully locked.

Both original images resolved identical dependency freezes: Alembic 1.20.1,
FastAPI 0.136.3, SQLAlchemy 2.1.10, psycopg/psycopg-binary 3.3.10, Pydantic 2.14.4,
Starlette 0.52.1 and Uvicorn 0.49.0, on Python 3.12.16 in the built images.
The corrected image reused those dependency layers. Full freezes/build logs and
synthetic snapshots/backups are private artifacts outside Git under
`/tmp/cartarch-dev012/`; no environment-file contents or credentials are committed.

Build procedure (all builds exit 0, no push):

```sh
git archive 9eaf19f2784aac4a999abbd4d937d8236d7febdf > /tmp/cartarch-dev012/v4.tar
git archive 9150a99a13db53c02bb894711da63bf3b59da60c > /tmp/cartarch-dev012/v5.tar
# Extract archives into matching isolated build contexts.
docker build --label cartarch.dev012.run=50518c18bc --label org.opencontainers.image.revision=9eaf19f2784aac4a999abbd4d937d8236d7febdf --build-arg APP_VERSION=v4.20.14 -t cartarch-dev012-v4:50518c18bc /tmp/cartarch-dev012/v4
docker build --label cartarch.dev012.run=50518c18bc --label org.opencontainers.image.revision=9150a99a13db53c02bb894711da63bf3b59da60c --build-arg APP_VERSION=dev -t cartarch-dev012-v5:50518c18bc /tmp/cartarch-dev012/v5
# Corrected context overlays only app/deck_service.py and app/routes/admin.py.
docker build --label cartarch.dev012.run=50518c18bc --label org.opencontainers.image.revision=9150a99a13db53c02bb894711da63bf3b59da60c --label cartarch.dev012.patch=40c6d999ea3e15bd663b1a5dd9a533076fe16df8e94ba211a91fa8e7681f22a8 --build-arg APP_VERSION=dev -t cartarch-dev012-v5-fixed:50518c18bc /tmp/cartarch-dev012/v5-fixed
```

Runtime differences were image identity/`APP_VERSION`, isolated database target and
`COMMANDER_V5_ACTIVE`. `COMMANDER_V5_SHADOW=false` was explicit; active v5 enables its
required evaluation service. All instances used development-mode startup with
synthetic session/account secrets. Production startup secret/TLS controls were not
rehearsed with production values. There were no automatic application-startup
migrations on PostgreSQL; migration commands ran separately, as in PreSync.

## Baseline, upgrade and data integrity

Actual v4 `python -m alembic upgrade head` initialized revision `6b8e75cf3da3`.
Synthetic bootstrap created an administrator and cached synthetic card metadata;
supported account creation, deck creation, import/placement, variant sharing,
legacy assessment persistence and game creation operations populated the fixture.

Baseline: 54 tables excluding Alembic bookkeeping, 101 rows, three accounts, seven
decks (one untracked), 19 inventory memberships, twelve commander anchors, partner
role tags, one shared-card link, numeric declarations, legacy assessments, combo
caches, one game and two seats. The main/shared composition was 100 cards; other
fixtures intentionally included incomplete contents. No real owner data was used.

`pg_dump -Fc --no-owner --no-acl` and `pg_restore --exit-on-error` into the separate
restore instance both exited 0. Baseline and restored sorted logical snapshots had
identical SHA-256:
`aededc88bf62eb4d850fa28fe6c85d552fcc6894dcd6dacfa9248adb301bdad9`.
This compares row values, including timestamps and relationships, not merely counts.
A real v4 application subsequently authenticated and exercised the restored data.

Candidate `python -m alembic upgrade head` advanced to `f5c0c20261214`. All 101 rows
in every existing table remained exactly equal; only three new Commander tables
were added (57 total). Repeating `upgrade head` succeeded without change.
V5 saved evaluations, explicit composition-scoped answers and legacy archives.
Appending over 100 keeper evaluations retained exactly 100. A supported inventory
write added two cards after upgrade; the owner's numeric declaration stayed 3.

Actual v4 then added one card through authenticated HTTP manual import and three
through supported import/placement, renamed the deck, refreshed legacy estimates,
retired a history-linked deck and hard-deleted a separate deck. Final main composition
was 106 cards: 100 baseline + 2 v5 + 1 HTTP rollback import + 3 service rollback import.
The manual import merged into the existing membership; an initial harness expectation
of 105 was corrected after reconciling row snapshots, without changing application
behavior or hiding data loss.

Unrelated keeper evaluations, intents and legacy archives matched byte-for-byte
before/after actual-v4 operations. Returning to v5 preserved its applicable answer,
invalidated the edited deck's composition-scoped answer, identified the v4-written
cache fingerprint as stale, and recovered it through a successful mocked refresh.
Numeric declaration, partner/shared membership, public token, API token, game and
seat history survived. Expected deletion/retirement effects were checked separately.
After corrected account cleanup there were two accounts, five decks, sixteen inventory
rows, eight commander anchors, one share, one game and two seats (206 total rows).
Snapshot hashes are integrity evidence for this fixture, not production fingerprints.

## Operation matrix

Real HTTP checks used cookies, CSRF and bearer authentication against running images;
service checks used each image's actual `SessionLocal(autoflush=False)` and application
handlers/services. No current source tree was mounted over either application.

| Operation | Exact v4 on expanded schema | Corrected v5 / return |
| --- | --- | --- |
| Startup, health, login, dashboard/account/collection/deck/game pages | Passed | Passed, legacy and active modes |
| Collection read, manual import write, deck import/edit | Passed | Writes retained; fresh-install operations passed |
| Partner roles/anchors and shared variants | Read and membership preservation passed | Canonical composition preserved |
| Numeric declaration and local legacy refresh | Passed | Declaration 3 retained; active refresh produces v5 assessment |
| Public token share and existing bearer API | Passed; cross-user deck access denied, private intent absent | Same token/contracts passed after return |
| Read v5 normalized combo payload | Passed; additional prerequisite fields tolerated | Old fingerprint rejected as stale and recoverable |
| Background combo refresh, upstream failure then success | Mocked failure preserved cache; subsequent success wrote old-compatible cache | Mocked refresh recovered fresh evidence |
| Retire game-linked deck | Passed; game/seats preserved | Retired deck retained |
| Hard delete unrelated deck with populated v5 records | Passed; database FK cascade cleaned children | No orphaned records |
| Delete account owning active deck | **Failed**: pending deck/location deletes before bulk location cleanup | Fixed and passed on upgraded restored baseline |
| Delete account owning retired deck | **Failed**: retired deck skipped; NOT NULL user FK blocks deletion | Fixed and passed on main rehearsal |
| Delete empty account; refuse deletion of game-history owner | Passed in separate exact-v4 probe | Existing protections retained |
| Reversible account deactivation | Passed in exact v4 | Recommended temporary rollback restriction |
| Unrelated v5 history/answers/archive preservation | Byte-for-byte equality | Applicable answers retained; history stays bounded |

The active-deck deletion failure also reproduced on the **original v4 schema** and
starting candidate. Retire-first was attempted and failed too; it is not a supported
workaround. Attempting hard deletion through the old service after retirement returned
false because its normal lookup excludes retired decks. These failures are retained
in private logs, not counted as passes. Failed account transactions rolled back.

Candidate fixes are deliberately small: hard account cleanup includes owned retired
decks, and the composed delete path explicitly flushes queued deck/location changes
before bulk cleanup, without committing early. Five new regression cases use production
autoflush settings, populated v5 tables, unrelated-user records, active/retired decks,
injected post-flush failure/rollback/retry and ownership isolation. Existing history
protection remains intact. No constraints or migration history were weakened to make
old-binary tests pass.

## Migration review and timings

| Command/stage | Exit | Seconds (including process/container overhead) |
| --- | --- | --- |
| Build exact v4 / initial v5 / corrected v5 | 0 / 0 / 0 | 20.100 / 30.056 / 4.377 |
| Actual v4 `python -m alembic upgrade head` | 0 | 1.630 |
| Baseline `pg_dump` / separate `pg_restore` | 0 / 0 | 0.107 / 0.587 |
| V5 upgrade / repeated upgrade | 0 / 0 | 0.792 / 0.800 |
| Clean v5 installation / repeated upgrade | 0 / 0 | 1.190 / 0.807 |
| Old PreSync `python -m alembic upgrade head` | **255** | 0.795 |
| Compatible candidate migrator on expanded schema | 0 | 0.777 |
| Return migration / service data verification | 0 / 0 | 0.806 / 1.128 |
| Injected migration failure assertion / successful retry | 0 / 0 | 1.075 / 0.931 |
| Corrected retired-account / active-account cleanup | 0 / 0 | 1.096 / 1.259 |

Eight real HTTP runtime passes covered restored v4 baseline, v5 off/on, exact-v4
rollback, corrected-v5 return off/on and fresh-v5 off/on. Each took 2.18–2.63 seconds
from container start through assertions, excluding container shutdown; these are small
synthetic smoke timings, not capacity or production latency measurements.

All three additive migrations were reviewed:

- `f5c0a20261214`: independent evaluation table, deck CASCADE FK and `(deck_id,id)` index.
- `f5c0b20261214`: one nullable-answer intent row per deck, composition fingerprint,
  deck primary key/CASCADE FK.
- `f5c0c20261214`: archive table, deck CASCADE FK and unique `(deck_id,fingerprint)`.

There are no alterations to old columns or data rewrites. PostgreSQL transactional
DDL was verified by injecting failure at the second table creation: the first table
and revision advance rolled back, leaving `6b8e75cf3da3`; retry succeeded. Fresh and
upgrade reruns were idempotent at head. Destructive downgrade functions exist but
were neither invoked nor proposed for binary rollback.

Alembic comparison reported the **same 16 operations across nine pre-existing tables**
on baseline, upgraded, fresh and final databases: `audit_scans`, `commander_global_stats`,
`deck_play_profiles`, `deck_sim_results`, `game_live_states`, `game_sessions`,
`live_action_conflicts`, `showcase_location_sources`, `wishlist_shares`. Normalizing
only diagnostic memory addresses gave the same drift SHA-256 in all four cases:
`3dc6bb1651f5fb380e36f3afccedc35378eef772cd1d089e6deec22008504f86`.
No Commander-table drift and no unrelated schema repairs.

Existing `scripts/check_migrations.py` remains useful for fresh/current-chain migration
validation, but does not itself execute the previous binary. This rehearsal used the
actual archived v4 chain and image. Its separate infrastructure did not relax the
normal test endpoint guards or use normal development/regression databases for restore.

## Repository-managed deployment review

Read-only inspection of local GitOps source at
`cd9afab0e271a7ae2962ada891105816ec66073c` found:

- Cartarch `publish.yml` triggers on `v*.*.*` tags or manual dispatch, validates,
  publishes the tested image, then runs release/deployment follow-up automation.
  `publish-dev.yml` publishes on main pushes. Feature-branch PR CI only verifies.
- `clusters/talos/argocd/image-updaters/cartarch.yaml` uses unbounded semver selection
  and Git writeback. A newly published v5 major could be selected without a major cap.
- `clusters/talos/argocd/apps/cartarch.yaml` enables automated synchronization,
  pruning and self-heal. A manifest pin alone may be overwritten without coordinating
  the updater/reconciler.
- Deployment, PreSync migration job and scheduled jobs share an image alias in
  `clusters/talos/manifests/cartarch`. PreSync runs `alembic upgrade head` then
  `alembic current`. Rolling that alias back to v4 reproduces the unknown-revision
  failure before application startup, despite the old application itself starting.
- Existing `docs/runbooks/release-retraction.md` describes tag retraction (marked
  unverified) and fallback immutable-image pinning. It does not solve the newer
  revision/old migrator conflict. Do not use tag removal as a validated rollback path.

This describes a repository snapshot, **not verified live configuration**. No Kubernetes,
ArgoCD, production database or production credentials were queried or changed.

## Proposed production runbook — requires separate authorization

1. **No-go until safeguards are prepared and reviewed:** independent CI for this
   corrective checkpoint; exact deployable application and migrator image digests;
   accepted account-deletion restriction or newly rehearsed rollback binary; separately
   selectable compatible migration image; updater major-version cap or explicit manual
   promotion. Keep v5 activation false for an initial compatibility rollout.
2. Before any authorized release, reconcile the reviewed GitOps snapshot with actual
   approved configuration. Prevent updater/auto-sync races, pin immutable application
   and migration digests independently, and coordinate background jobs. Never assume
   a mutable major tag or tag deletion is a rollback control.
3. Establish a maintenance/write policy, take an identified consistent backup, verify
   storage capacity and restore credentials, and prove restoration on a separate target.
   Record the recovery point and plan for writes made afterward. Stop application writes
   before migration; run the validated **candidate migrator**, check head and integrity,
   then start the candidate with legacy presentation.
4. Go only after health/authentication, collection/import/deck operations, public/API
   isolation, declaration preservation, game-history integrity and error monitoring pass.
   Active v5 presentation is a separate explicitly approved step. Neither a fresh cache
   nor this rollback rehearsal proves exhaustive card-interaction coverage.
5. Prefer presentation rollback for presentation-only defects. Restart the current image
   with active false; choose shadow mode explicitly. Records remain intact.
6. Trigger binary rollback for candidate startup/authentication or material application
   regression when the database remains sound. Stop candidate writers/workers, retain the
   expanded schema, run/retain the **compatible candidate migration job**, and start the
   exact validated old application digest. Do not run the old migration job against the
   new revision. Defer account deletion; use supported deactivation. Verify representative
   reads/writes, API/share permissions and game history before reopening traffic.
7. Return to v5 with the compatible migrator and validated candidate image. Preserve all
   legitimate rollback writes; recheck composition-scoped answers and allow stale cache
   recovery. Never overwrite numeric declarations to match new bracket terminology.
8. Use database restore only for integrity failure or unrecoverable schema/application
   failure under a separately approved disaster-recovery plan. Stop all writers, restore
   to a verified separate target, compare logical/schema checks and reconcile post-backup
   writes before switching connections. A baseline restore alone would discard legitimate
   writes demonstrated in this rehearsal; it is not normal binary rollback.

Stop/go criteria must include exact target identity, current revision, backup restore
proof, migration completion, no unexplained data differences, privacy checks and the
known operation restrictions. Any unexplained write loss, FK errors outside the known
restricted operation, authentication failure, privacy breach or incompatible migration
job is a no-go. No live safeguard or production procedure was executed in this batch.

## Validation and cleanup checkpoint

Final validation commands/counts, mandatory hook results and cleanup confirmation are
recorded in the DEV-012 implementation-ledger entry. Private command manifests retain
exact container arguments, exit codes and timings; credentials/backups remain outside
Git. Only sanitized documentation and the small tested cleanup correction are committed.

The local orchestration commands below were executed from the repository with the
virtual environment; their helpers and per-step logs remain private outside Git.
`lib.py` verified each Docker target before invoking the exact image's migration,
service or HTTP command. This was a supervised one-off rehearsal, not a new general
purpose production deployment script.

| Actual orchestration command | Exit / interpretation |
| --- | --- |
| `.venv/bin/python /tmp/cartarch-dev012/setup.py` | 0, source builds and separate infrastructure |
| `.venv/bin/python /tmp/cartarch-dev012/baseline.py` | 0, baseline/restore/upgrade/fresh schema; explicitly asserts old migrator exit 255 |
| `.venv/bin/python /tmp/cartarch-dev012/runtime.py` | 1, four successful HTTP modes then actual-v4 account deletion failure |
| `.venv/bin/python /tmp/cartarch-dev012/probes.py` | 1, original-schema/candidate reproduction succeeded; retire-first workaround failed |
| `.venv/bin/python /tmp/cartarch-dev012/probes2.py` | 1, old hard-delete lookup excludes already-retired deck |
| `.venv/bin/python /tmp/cartarch-dev012/build_fixed.py` | 0, corrected candidate build |
| `.venv/bin/python /tmp/cartarch-dev012/continue.py` | 1, corrected account cleanup succeeded; quantity expectation needed reconciliation |
| `.venv/bin/python /tmp/cartarch-dev012/count_run.py` | 0, reconciled baseline and both rollback imports |
| `.venv/bin/python /tmp/cartarch-dev012/continue2.py` | 0, corrected return assertions and both runtime modes |
| `.venv/bin/python /tmp/cartarch-dev012/final_rehearsal.py` | 0, migration failure/retry, active-account fix, fresh runtime modes |
| `.venv/bin/python /tmp/cartarch-dev012/limits_run.py` | 0, actual-v4 deactivation/empty-account/history guard |
| `.venv/bin/python /tmp/cartarch-dev012/integrity_run.py` | 0, final memberships/cascades/history/versions |
| `.venv/bin/python /tmp/cartarch-dev012/cleanup.py` | 0, verified rehearsal resource cleanup |

A preliminary host-port HTTP probe failed because the internal network intentionally
isolated ingress; the final runtime harness uses actual in-container loopback HTTP.
Failures above are investigation evidence, not waived successful-operation claims.

Cleanup removed all run-labelled containers, all three disposable volumes and the
internal network; post-removal label queries returned no resources. Verified local
images and owner-readable private logs, synthetic backups, snapshots and temporary
build contexts remain under local storage for review, outside Git; they were not
published. The ordinary development application/database and regression endpoint were
not repurposed or removed. No production cleanup or live action was performed.
