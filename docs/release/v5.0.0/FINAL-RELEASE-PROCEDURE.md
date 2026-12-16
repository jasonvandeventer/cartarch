# Consolidated v5 release procedure

Prepared 2026-12-16. This supersedes the operational prerequisites in the original
DEV-013 proposal; its application/rollback acceptance evidence remains applicable.
It authorizes no production operation. There is **one production rollout**, not a
preliminary same-version pin rollout or a preliminary corrected-v4 deployment.

## Fixed scope and remaining gates

Current main: Cartarch `bc5482a5f1890399c7ac90c1fe1904fe3aa950fd`; GitOps
`b786331fce522d8450a8cf988cb0361c59672081`. Production remains v4.20.14 at digest
`sha256:44d00eab46baf73a491e89273ca7795f9bafcb6dcd312bb7fc8ce95b737bf77a`, database
revision `6b8e75cf3da3`. Target is v5.0.0 / `f5c0c20261214`, initially legacy
presentation (`COMMANDER_V5_ACTIVE=false`, `COMMANDER_V5_SHADOW=false`).

Already complete: protected main branches, restricted immutable release tags,
owner-reviewed publication environment, read-only workflow defaults, production
candidate-only updater routing and independent authenticated development writeback.
Do not repeat their installation or expand this release into further hardening.

Material remaining gates are (1) a demonstrated production-data recovery point,
(2) approved final publication identities, (3) final required CI on the exact PR
head, and (4) owner authorization for the production operations below. Remote
registry digests cannot be finalized before authorized publication. Local Docker
image IDs are not registry manifest digests.

## Recovery discrepancy and shortest recovery path

REL-001.6b.3 downloaded five objects for `20261216T030000`; complete gzip checks,
local SHA256 identities and WAL source headers passed. All four Barman extraction
commands exited zero. Its embedded manifest described timeline 1 / LSN
`0/3000028–0/3000120`, not this timeline-6 backup at `5E/99002298`. No recovered
PostgreSQL server was started. All private copies were destroyed; cleanup was
independently verified and the dedicated R2 credential was owner-confirmed revoked.

A synthetic reproduction using the **actual Barman 3.18.0** directory-copy and
filter functions confirms that the concurrent backup path copies an existing
`backup_manifest` unchanged: it neither excludes that file nor creates a fresh
manifest. Treating any such file as the authoritative manifest for the new backup
was a validation/provenance defect. The old manifest is consistent with a prior
base-backup copy of the same cluster, but its exact historical origin cannot be
proved from the retained evidence. There is **no demonstrated production data
corruption**, and also **no demonstrated usable physical recovery point**.
Do not delete the stale manifest and call the backup verified, regenerate a
manifest and call it independent evidence, or resume the destroyed rehearsal.

Sources: [Barman directory-copy implementation](https://github.com/EnterpriseDB/barman/blob/release/3.18.0/barman/cloud.py),
[exclusions](https://github.com/EnterpriseDB/barman/blob/release/3.18.0/barman/postgres_plumbing.py),
and [PostgreSQL manifest verification scope](https://www.postgresql.org/docs/18/app-pgverifybackup.html).
Synthetic reproduction and hashes: `/tmp/cartarch-release-final/manifest-copy-result.json`.

Use a separately authorized **logical production database backup and isolated
restore** to close the release gate. This avoids another R2 credential and the
physical archive's manifest/WAL ambiguity. Reuse the proven disposable offline
KVM, encrypted storage, memory locking and owner-assisted privilege separation;
do not change production networking or introduce recovery Kubernetes resources.
The existing DEV-013 dump/restore rehearsal establishes the basic tooling path.

The concrete authorization must allow a read-only `pg_dump` of database `cartarch`
using existing local PostgreSQL peer access in the current primary pod, exporting
private data only into encrypted, no-swap recovery storage. No Secret extraction,
new credential, production backup-policy change or production database write is
needed. Resolve the current primary immediately before the operation; do not assume
it remains `cartarch-prod-1`.

Use PostgreSQL 18.3 tools. Keep an explicit `REPEATABLE READ READ ONLY` transaction
open on that primary/database, export its snapshot, and pass it to:

```sh
# Run by the restricted host acquisition service; stdout goes only to encrypted storage.
# PRIMARY and SNAPSHOT are verified non-secret identities, not credentials.
kubectl exec -n cnpg-system "$PRIMARY" -c postgres -- \
  env PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=300000' \
  pg_dump -U postgres -d cartarch --format=custom --no-owner --no-acl \
  --lock-wait-timeout=5s --snapshot="$SNAPSHOT"
```

Capture schema/revision, table counts, constraints/indexes, extensions and sequence
state in the **same exported snapshot**, without printing row contents. Roll back
the snapshot-holder transaction promptly after dumping/comparison metadata; cancel
on lock waits, capacity pressure, health regression or the five-minute bound. The
snapshot is the recovery point; continuing production writes are outside it.
A read-only dump takes ACCESS SHARE locks and adds read load; it is not zero impact.

Hash the encrypted-storage dump, inspect its TOC, and restore into a uniquely named
empty database inside the no-NIC recovery VM using:

```sh
pg_restore --exit-on-error --single-transaction --no-owner --no-acl \
  --dbname=cartarch_release_recovery /recovery/cartarch.dump
```

No application starts. Require every restore command to succeed and use an
explicit read-only transaction for revision `6b8e75cf3da3`, complete expected table
inventory, matching snapshot counts and sequence definitions, schema/constraint/index
comparisons and representative relationship/orphan checks. Sequence counters are
not MVCC snapshot data: compare their definitions and check restored next-value
safety against restored key maxima, not equality with a changing live counter. Run the recovered
revision's existing migration preflight against this isolated copy only if covered
by authorization. Do not infer exact row equality from counts alone. A database
logical backup does not preserve cluster roles/passwords or provide WAL PITR;
record the existing owner/extension recreation requirements for disaster recovery.

Retain an owner-encrypted dump plus its verified hash and schema metadata through
the release/rollback window, with its decryption secret held by the owner, outside
Git and separate from disposable VM keys. Confirm a durable approved destination
and decryptability before relying on it; ephemeral-key-only storage is insufficient
for the retained release backup. Destroy disposable restored data with the existing
identity-checked cleanup. During maintenance, after all application/scheduled writes
are held, capture a fresh logical backup and repeat the isolated verification if
the proven snapshot predates intervening writes. No migration proceeds without the
agreed recovery point and verified retained copy.

## Artifacts and publication

1. Reconcile PR #186 with current main; preserve all protected publication controls
   and the PostgreSQL comparison CI marker. Finalize Chronicle/README as v5.0.0.
   The draft PR includes the single-field major-5 proposal and its strict tests.
   Installed main remains at major 4 until the owner authorizes merging that exact
   CI-approved head. No additional policy commit is needed after approval. Release date must
   match the actual approved release date if it differs from preparation.
2. Prepare v4.20.15 from exact v4.20.14 plus the already rehearsed two-file account
   cleanup fix, final version records and the publication-safety backport. No v5
   schema/features enter this artifact. Its old migration chain remains unsuitable
   after schema expansion. Existing DEV-013 original/expanded-schema rollback
   matrix remains applicable to unchanged application fixes; validate final metadata
   and protected publishing files separately. **Publish it; do not deploy it first.**
3. Keep both release-tag protection rules active. Use the existing owner-controlled
   creation-window procedure for exactly `v4.20.15`, then close the window; repeat
   only for exactly `v5.0.0`. Never add routine bypass or relax tag immutability.
   Before v5 publication, authorize the policy major change and add only the exact
   `v5.0.0` tag to the publication environment's selected tags (retain v4 pattern,
   no branches, owner self-review allowed, bypass disabled). No generalized settings
   changes are required.
4. Publish each exact approved/tested source through the protected workflow and
   record successful verification/build/push job IDs, source commits, provenance
   and actual GHCR manifest digests. The existing downstream `verify-deploy` job
   assumes publication immediately becomes live; it may correctly report NOT LIVE
   for the deliberately undeployed rollback artifact or staged v5 artifact. That
   reporting failure is not a failed build/push and must not trigger a deployment,
   republish or historical workflow rerun. Deployment verification below is the
   authoritative release check. No workflow redesign is added to this critical path.
5. Merging PR #186 triggers normal `publish-dev.yml` and may run development-only
   migration/replacement through `cartarch-dev-images`. Explicitly include this in
   merge authorization and require development health before production promotion.

## One production GitOps change and maintenance window

The refreshed seven-file [independent-pins.patch](independent-pins.patch) is based
on GitOps `b786331...` and has already passed complete Kustomize/semantic checks.
It initially retains the current digest for all three roles. **Do not merge/sync
that same-version intermediate tree.** Combine its alias/override removal with the
final reviewed v5 digest selections in one GitOps release PR. Use the existing
`prepare_commander_release.py` against the exact current GitOps commit and real
artifact lock; its stub render directory is never deployable. Complete validation
must use the actual GitOps tree with the unchanged SealedSecret.

The one reviewed deployment change must:

- Independently select application, migrator and scheduled images by digest; initial
  v5 release may select the same verified v5 artifact for all three roles.
- Remove `.argocd-source-cartarch.yaml` and shared/fallback image overrides.
- Preserve candidate-only `main:cartarch-image-candidates`; update only the production
  manifest alias and explicitly approved major discovery constraint. Never merge the
  updater-owned candidate branch/override into main or require a candidate rebase.
- Keep development tracking/writeback at `cartarch-dev-images` and its selected image.
- Set both v5 flags false and suspend the ingestion CronJob for maintenance. No changes
  to namespaces, services, secrets, database, storage, controllers or networking.

Run trusted `no-archiver` CI and the existing complete render/semantic role-isolation
checks. Preserve main PR/check/conversation/linear-history requirements; no bypass.

During the authorized window:

1. Recheck only material drift: exact heads/digests, healthy applications/DB/updater,
   no active Argo operation/migration/ingestion, current database head, retained
   recovery copy and operator availability. Save live pod/job IDs and original holds.
2. Hold root reconciliation using the existing validated skip-reconcile mechanism,
   then production auto-sync. Verify the holds persist. Do not suspend Image Updater;
   it cannot deploy candidate writes or overwrite reviewed main pins.
3. Stop/drain all production writers, including the application/background workers,
   scheduled ingestion and any identified external writer, under the same maintenance
   authorization. Suspension does not terminate an already running CronJob: wait for
   it or stop for an explicit decision. Take/verify the final recovery-point backup
   as described above. Use the owner-approved maintenance duration; unexpected writes
   after the snapshot invalidate a claimed zero-loss rollback point.
4. Deliberately squash-merge the exact CI-approved GitOps PR without admin bypass.
   Perform a normal full Argo sync at that exact merge SHA. PreSync must run the
   **v5** pinned migrator to `f5c0c20261214`; its `backoffLimit: 1` permits a retry.
   Observe schema/job completion before the Deployment replaces its single pod.
   Recreate strategy means temporary unavailability; no zero-downtime claim.
5. Verify new application/migration imageIDs, head revision, Ready 1/1, Healthy/Synced,
   `/version` v5.0.0, login/private/public/API smoke checks, legacy presentation,
   CNPG health and no unintended writes/objects. Record actual duration and pod/job
   identities. A timeout is not proof an operation stopped; inspect before retry.
6. Restore only saved reconciliation settings. Resume scheduled ingestion only after
   compatibility checks; account for missed runs inside its 3600-second deadline.
   Observe its next natural execution, not an invented run solely for evidence.
7. If separately included in the **same consolidated owner authorization**, activate
   v5 only after acceptance by a reviewed flag-only GitOps change. Observe expected
   pod replacement and private/public/owner-intent behavior, then the agreed soak.
   Otherwise stop in verified legacy mode and leave activation off. No automatic
   activation is inferred from merging or publication.

## Rollback and stop conditions

Stop on unknown database head, failed backup/restore, failed required CI, unexpected
render difference, wrong artifact, ineffective holds, migration failure or production
health/identity changes outside the plan. Capture sanitized evidence; do not blindly
retry or declare a failed migration transaction rolled back.

First rollback option: keep v5 binary/schema, turn `COMMANDER_V5_ACTIVE=false` and
`COMMANDER_V5_SHADOW=false` through a reviewed change. If binary rollback is needed,
change **only the application pin** to verified corrected v4.20.15. Retain the v5
migrator at `f5c0c20261214`; retain the separately compatible scheduled image and
keep scheduled writes suspended until verified. A full rollback sync can recreate
the migration hook; it must never run the old v4 migrator against the expanded DB.
Do not use `alembic downgrade`, restamp, mutable tag rollback or deletion/recreation
of production storage. DEV-013 already tested corrected-v4 active/retired deletion,
failed transaction/retry, unrelated-user preservation and return to v5.

Database restore is a disaster-recovery decision, not routine binary rollback. It
requires explicit authorization naming the retained snapshot, destination, outage,
and loss/reconciliation of any later writes. Keep production stopped until that
choice is approved. No destructive restore is implicitly authorized by this plan.

## Consolidated owner decisions

**Recovery authorization:** one bounded read-only production logical dump, same-snapshot
aggregate/schema inspection, encrypted retention destination and owner-held decryption
secret, offline isolated restore/verification and cleanup using existing privileged
execution. This is the one missing recovery proof; no new R2 token or network project.

**Release authorization after that proof and final CI:** exact reviewed v4/v5 source
heads and publication tags; policy major-5 change and exact-tag environment allowance;
protected publication/tag creation windows; PR #186 merge and normal dev deployment;
exact GitOps release PR merge; maintenance writer holds, fresh verified backup, v5
migration/retry and pod replacement; validation/soak, resumption and conditional
flag/binary rollback. Include optional post-verification activation explicitly.
A destructive database restore remains a distinct emergency decision if needed.

No actual production dump, publication, tag creation, main merge, deployment, migration,
restart or activation is performed by this local preparation.
