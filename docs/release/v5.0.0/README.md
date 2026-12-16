> **Current release path:** [Consolidated final procedure](FINAL-RELEASE-PROCEDURE.md).
> Main-branch/tag protections and development updater isolation are complete.
> Independent pinning is combined with the v5 rollout; corrected v4 is published
> for rollback without a preliminary production deployment. The historical
> DEV-013 evidence below is retained; its installation checklist and old GitOps
> base are superseded. The refreshed proposal patch targets GitOps `b786331...`
> and still deliberately requires real published digests.

# DEV-013 release proposal — owner review required

This proposal was prepared from Cartarch `b3aa7267afb5a5014764bb878abec7cc4982f93a`
after independently confirming CI #1245 (run `49639085376`) passed all three jobs.
Nothing here authorizes a publication, tag, merge, deployment or v5 activation.
Initial production presentation **must remain legacy**: `COMMANDER_V5_ACTIVE=false`
and `COMMANDER_V5_SHADOW=false`. Activation is a separate later decision.

## Recommendation and outstanding decisions

The local engineering acceptance record supports owner review of a staged compatibility
release. The corrected v4 candidate resolves the account-cleanup failures found in
DEV-012; the old migration chain must still never be selected for an expanded database.
This is not a claim that live production safeguards are installed or verified.

| Disposition | Item | Required action / boundary |
| --- | --- | --- |
| Resolved locally | Actual v4 active/retired account deletion, rollback/retry and v5 FK cleanup | Use the corrected candidate, not unchanged v4.20.14 |
| Resolved in proposal; operational prerequisite | App, migrator and scheduled-job image selection | Review/apply independent immutable pins; keep compatible migrator during binary rollback |
| Release blocker until owner-approved setup | GitHub `production-publication` environment protection and GitOps branch permissions | Configure/verify required reviewers, no unauthorized bypass, protected deployment branch; environment declaration alone does not create reviewer protection |
| Release blocker until separate approval | v5 major promotion | Review policy change from major 4 to 5 together with deployment pins, backup, monitoring and rollback availability; policy currently stays 4 |
| Owner decision | Automatic patch/minor deployment | Automatic discovery/writeback remains within the selected major on a non-deployed candidate branch. Direct unattended deployment is held until a digest/compatibility promotion gate exists, or owner accepts reviewed promotion. Do not equate candidate automation with automatic deployment |
| Release preparation prerequisite | Final version records and registry manifest digests | Promote reviewed draft Chronicle/README records, rebuild/test final release artifacts, publish only with authorization, then record actual registry digests. Do not substitute Docker image IDs for registry manifest digests |
| Release blocker until authorized preflight | Backup recovery point, restore access, maintenance window, monitoring/operator ownership | Verify against production only under later explicit authorization; no live infrastructure was inspected here |
| Known operational limitation for review | Partial interaction/prerequisite coverage, subjective deck strength | Supported minimum is useful evidence, not exhaustive verification or advice to downgrade; do not infer unknown intent |
| Known operational limitation for review | Older still-fresh combo evidence can lack setup details | Preserve that limitation until ordinary successful refresh; never mark missing setup as known empty |
| Deferred enhancement | Exhaustive engine solving, every ordinary card, large shared-variant query optimization, versioned public bracket API | Outside this release; current public/API contracts and privacy stay unchanged |
| Deferred, pre-existing | Nine-table schema drift | No Commander drift or unrelated repairs; see DEV-012 report |

“No owner input required for unchanged deck answers” does not authorize these operational
choices. DEV-013 delivers a concrete proposal for that review; it does not silently
accept reduced operational controls or declare production approval.

## Final compatibility and acceptance matrix

| Area | Evidence | Result / limitation |
| --- | --- | --- |
| Rules and legality lifecycle | Fresh public announcement comparison; prior independent ban audit; dated rules tests | All 59 categorized Game Changers match exactly: 17 disruption, 15 tutors, 11 resource advantage, 12 permanent fast mana, 4 combo pieces; separate dated unban overlay retained |
| Reviewed interaction corpus | Retained audited 1,360-feature snapshot hash; all 19 reviewed outcome records and 21 added Oracle records compared | Integrity preserved; no arbitrary cross-card solver claim |
| Evidence integrity | DEV-010 regression record plus current full suites and synthetic comparisons | Six independent dimensions, intent/setup uncertainty, known conflicts during incomplete evidence, canonical roles/membership, bounded pagination/retry/cache aging retained |
| Six authorized development decks | New database-enforced read-only comparison against prior fingerprints and saved answers | All six compositions, numeric declarations and applicable owner answers unchanged; private reports outside Git |
| Legacy/current terminology | DEV-010.5 acceptance and current comparison tests | Reconstructed development estimates distinguished from historical production results; baseline 2 is not a downgrade recommendation |
| Private/public/API behavior | DEV-011 inventory; current browser/API/isolation suites; actual-container HTTP checks | Private findings stay private; public/token/API allowlists and numeric declarations preserved |
| Flag reversibility | Legacy/active/return runtime modes and browser regressions | No global activation; legacy presentation does not erase v5 records |
| Fresh install / upgrade / backup | DEV-012 and fresh DEV-013 disposable runs | Actual old migration chain, exact logical restore, additive head upgrade, repeatability and unchanged baseline rows verified |
| Corrected actual-v4 rollback | Exact v4 source plus two-file backport; original and expanded-schema account matrix | Active/retired cleanup, failed transaction recovery, retry and unrelated-user preservation pass |
| Return to v5 | Actual imports/edits during rollback, local caches/answers and final candidate runtime | Legitimate writes survive; composition-stale owner answers/cache invalidate and recover |
| History and retention | Actual retire/hard-delete/cascade checks; regression suite | Game-history deletion refusal preserved; latest 100 v5 snapshots per deck, archives/answers unaffected by retention |
| Deployment safety | Local Kustomize 5.8.1 render, role/reference validation, patch applicability, publication policy tests | Proposed separation works locally; cluster admission, permissions and live controllers remain unverified by design |

Rules sources: [December 14 bracket update](https://magic.wizards.com/en/news/announcements/commander-brackets-beta-update-december-14-2026)
and [ban announcement](https://magic.wizards.com/en/news/announcements/commander-banned-and-restricted-december-14-2026).
The source review confirms the existing dataset; this batch makes no rules/legality change.
Prior detailed evidence remains in the implementation ledger, synthetic report, integration
inventory and DEV-012 report. Private deck findings are intentionally not repeated here.

## Corrected rollback candidate provenance

- Exact base: v4.20.14, `9eaf19f2784aac4a999abbd4d937d8236d7febdf`.
- Isolated local backport commit: `897933151d0bb227ed799f4164646b4f575d7fa6`, branch
  `rehearsal/dev013-v4.20.15` in `/tmp/cartarch-dev013/rollback-git`; push disabled.
- Only changed source: `app/deck_service.py` and `app/routes/admin.py` (11 additions,
  one deletion). No Commander v5 modules, schemas or unrelated features backported.
- [Reproducible patch](v4.20.15-account-cleanup.patch) SHA-256:
  `c1285b94b800a6906f7aa6b5fdaba516b6e713b308240b1c7178668a5a69eb5c`. Blank context-line spaces are normalized for clean diff checks;
  it applies to the exact baseline and produces the identical two-file source change.
  Original build patch/OCI label hash: `40c6d999ea3e15bd663b1a5dd9a533076fe16df8e94ba211a91fa8e7681f22a8`.
- Local provisional `APP_VERSION=v4.20.15` image:
  `sha256:3ce2ea8200fc3e099801636dc858d248396cf957552345e30f30671122fb1442`.
- Final local v5 proposal image, provisional `APP_VERSION=v5.0.0`:
  `sha256:52a721544b03628210ae5df1fdfd5f880824b5ed1683ca53a0bda0b6eb7807e3`.
  Base source is the starting commit above; runtime overlay consists only of
  `requirements.txt`, `scripts/prepare_commander_release.py` and
  `scripts/check_release_policy.py`. SHA-256 of their sorted filename/hash manifest:
  `1f9775373d39a96e99dba09f3df30110ebae2b7c3a60dce5bd751343a7283bb3`.

Baseline/initial runs also used unmodified v4 image
`sha256:92ebbfcdb0751284f6fbce619e4596397fd0d5a01ef93d3aa1c0f5e92668eb28`
(source `9eaf19f2784aac4a999abbd4d937d8236d7febdf`) and initial v5 image
`sha256:df993d3fe122b0de2597e0ea95ca3d0171405397f16e3dd0ece5dbb72adf73e8`
(source `b3aa7267afb5a5014764bb878abec7cc4982f93a`). The final v5 image was then
retested in both return/fresh legacy and active modes.

These are **rehearsal artifacts**, not published release images. OCI labels record base
commit and patch/file identities. Provisional APP_VERSION does not change the source
Chronicle: `/version` still derives from the existing 4.20.14 entry. Draft version records
below must be reviewed and promoted in a separately authorized release-preparation
commit before publication; the existing release-record guard would otherwise reject
publication. This preserves the requested strict code-only v4 backport and draft v5 notes.

Both builds used Python 3.12.16 and the dependency versions recorded in the private freeze
logs. The rollback image's old source dependency ranges remain unchanged. V5 explicitly
pins PyYAML 6.0.5 for manifest tooling; this version was already resolved transitively by
`uvicorn[standard]` in the initial DEV-013 image. Neither local image ID is a deployable
registry manifest digest. Final immutable registry references must come from the exact
approved, tested published artifacts, never from invented digests or mutable tag guesses.

## Rehearsal record

New independent Docker network, labels, credentials and volumes used PostgreSQL
`cartarch_rehearsal` at loopback ports 55450/55451/55452 and application port 18083.
Before every operation the harness verified container ID, run label, network, volume and
loopback binding. Internal networking/dead proxies blocked background external calls;
Spellbook success/failure responses were mocked explicitly. No production data was used.
Normal PostgreSQL regression suites used only `cartarch_test` at 127.0.0.1:55432.

The baseline again used actual v4 migrations (`6b8e75cf3da3`), supported synthetic
imports/accounts/decks/partners/shared memberships/declarations/legacy estimates/caches
and game operations. Backup restored into a separate target with exact logical equality.
Upgrade reached `f5c0c20261214` with all baseline rows preserved. Old `upgrade head`
again failed safely with exit 255; compatible v5 migrator succeeded before/after rollback.

Corrected-v4 real HTTP passed authentication, private collection/deck/game pages, manual
import, declaration, legacy refresh, public sharing, bearer API and cross-user denial.
Service operations passed imports/edits, compatible cache reads, failed/successful refresh,
history-linked retirement, hard deletion and active-deck account deletion with populated
v5 rows. Unrelated keeper evaluation/intent/archive rows remained byte-identical.

Eight additional cases ran the actual corrected binary with production autoflush disabled:
active and retired accounts × normal deletion and injected post-delete failure/retry ×
original and expanded schemas. Expanded cases populated all three v5 tables. Each failed
transaction restored the account, deck and v5 records; successful retry removed only the
correct owner and children. Cross-user records and history protections survived.

Return to v5 retained the baseline 100-card main deck plus six legitimate additions,
its rename/declaration and shared/partner membership. Changed composition invalidated
answers and old cache fingerprints, while unchanged answers remained applicable. Final
image fresh-install and return checks exercised both flag modes. Schema comparison still
matched the 16 pre-existing drift operations; no constraints were relaxed or downgraded.

An old full-test setup initially failed because normal `cartarch_test` retained three
v5-only fixture tables, absent from old metadata. That run was stopped (exit 130), the
first setup failure independently reproduced, and only those regression fixture tables
were removed before the clean old-suite rerun. **No expanded rehearsal database was
modified to hide rollback errors.** An account harness lookup initially used mixed-case
synthetic usernames; fixing it to match supported normalization resolved that harness error.

Full counts, command exits, artifact build timings, final hooks and resource cleanup are
in the DEV-013 implementation-ledger checkpoint. Detailed private logs, snapshots and
synthetic backups remain in `/tmp/cartarch-dev013/`, outside Git.

## GitOps proposal and local rendering

[gitops-proposal.patch](gitops-proposal.patch) applies to non-secret source at
vanfreckle-platform `cd9afab0e271a7ae2962ada891105816ec66073c`. That checkout and its
production-tracked branches were not modified. The patch deliberately contains invalid
`REQUIRED_*_MANIFEST_DIGEST` placeholders: it is reviewable and **not deployable**.
Never apply it before filling and validating the final artifact lock.

Changes proposed:

1. Replace the common image name with three distinct Kustomize identities:
   `cartarch-application`, `cartarch-migrator`, `cartarch-scheduled`, each independently
   rewritten to the approved repository at a manifest digest.
2. Retain the PreSync ordering and existing migration command/secret references; rollback
   changes only the application digest, retaining the compatible v5 migration image.
   A fourth independent migrator image repository is unnecessary: the same verified
   image can serve multiple roles, but selection is independent.
3. Suspend the price-ingest CronJob during rollout/rollback; retain its separately selected
   digest. In-process background workers necessarily use the application image and are
   stopped with it. Review/resume scheduled writes only after compatibility verification.
4. Remove the old `.argocd-source-cartarch.yaml` common-image/tag override so it cannot
   override reviewed pins. Preserve existing secret resources unchanged.
5. Keep Image Updater semver constrained to the explicitly selected `4.x` or `5.x` major,
   and change writeback to `cartarch-image-candidates`, never the deployed `main` branch.
   Application synchronization may continue to follow reviewed digest commits on main;
   an updater candidate or registry tag alone cannot change those commits.

The updater's documented [semver strategy](https://argocd-image-updater.readthedocs.io/en/release-1.0/basics/update-strategies/)
selects within a constraint and assumes immutable version tags. Its separate digest strategy
tracks one tag; these are not interchangeable mechanisms for semver discovery plus independently
pinned deployment artifacts. Candidate writeback therefore remains separate from promotion.

Use the offline helper after obtaining reviewed artifact metadata:

```sh
.venv/bin/python scripts/prepare_commander_release.py \
  --gitops /path/to/reviewed/vanfreckle-platform \
  --lock /private/approved-release-lock.json \
  --output /tmp/cartarch-reviewed-proposal
kustomize build /tmp/cartarch-reviewed-proposal/clusters/talos/manifests/cartarch
```

[release-lock.template.json](release-lock.template.json) intentionally fails validation
until real source commits/digests are supplied. The helper checks the exact local GitOps
commit, reads only named committed non-secret blobs, refuses output inside that checkout,
rejects unreviewed resource lists, and validates all three rendered references, disabled
flags, suspended schedule and PreSync order. It has no deployment/publication/network code.
It does not prove registry contents or constitute owner approval.

Local acceptance used Kustomize **5.8.1** with clearly synthetic, private render-only digest
fixtures, not claims of published images. Initial and rollback manifests rendered successfully;
only application digest and major policy changed. Additional image/init-container substitution
is rejected. The real source patch passed `git apply --check` in an isolated copy.

The render directory includes a secret-shaped **local stub** because existing encrypted
secret content was neither read nor copied. Only `proposal.patch` is suitable for review;
**never deploy the render directory or its stub**. No Kubernetes API/admission validation,
live controller discovery or production secret check was performed.

## Publication and promotion controls

`.github/release-policy.json` currently permits major **4** only. The publish workflow
checks it before registry credentials/push and requires a canonical existing release tag;
manual dispatch on main no longer skips directly into publication. Major 5 requires a
separate reviewed policy change. Publication also references the
`production-publication` environment; required reviewers and bypass restrictions must be
configured and independently verified before relying on that environment gate.

The workflow still validates and publishes the exact tested image. Its post-ship reporting
and live verification remain downstream. They were **not run**. Existing main-push dev
publication still targets development tags; the proposed production updater cannot select
those non-semver tags or directly modify deployed pins. Repository administrators or
another workflow with registry/Git write credentials could bypass repository policy: audit
permissions/branch protection during authorized production preflight, rather than claiming
this patch can control every privileged actor.

Automatic patch/minor **candidate discovery** remains enabled within the approved major.
Unattended promotion is safe only after a gate binds immutable artifact identity to its
validated schema requirements, compatible migrator, background-job compatibility, rollback
artifact and backup policy. That gate/controller is not invented by this proposal. Until
installed and rehearsed, reviewed digest promotion is required; owner acceptance of this
operating change is explicit. Major promotion must always require separate approval.

## Production runbook — not executed

### Preflight and go/no-go

- Obtain explicit approvals separately for release metadata/publication, GitOps promotion,
  production deployment and later v5 activation. Confirm who can stop rollout and restore.
- Require independent CI for the final proposal commit; verify release-record alignment,
  final tested application/rollback artifacts and manifest digests. Do not publish these
  provisional source/Chronicle-mismatched rehearsal images.
- Install and verify candidate-only writeback/independent pins while the approved major
  remains 4, **before** approving major-5 publication. Otherwise the old unbounded live
  updater could select a newly published v5 image before a planned rollout.
- Verify GitHub reviewer/branch protections and updater writeback branch. Neutralize existing
  direct-main updater writeback before introducing independent pins; coordinate auto-sync
  to avoid old overrides or controller races. Never use package/tag deletion as rollback.
- Reconcile the reviewed GitOps source with live configuration only under new authorization.
  Verify independent image roles, known current revision, migration image graph, secret
  access, available storage, monitoring and suspended scheduled writes.
- Take an identified consistent backup under the agreed write-maintenance policy. Verify
  restoration to a separate target, recovery time and procedure for post-backup writes.
- No-go on unverified image identity, old migrator/new revision, unreviewed controller writes,
  missing restore proof, unexplained logical differences, privacy failures, failed required
  tests, missing operator ownership or incompatible release records.

### Staged compatibility rollout

1. Keep both Commander flags false. Freeze or drain application writers/workers according
   to the approved maintenance plan; suspend scheduled writes before migration.
2. Run only the independently pinned compatible migrator. Verify successful exit,
   `f5c0c20261214`, no new drift beyond the recorded baseline, preserved logical records
   and completed backup. Never downgrade or restamp to make an old binary start.
3. Start the approved v5 application digest with legacy presentation. Verify health and
   exact release identity, authentication, collection/deck edits/imports, partners/shares,
   declarations, legacy refresh, private/public/API isolation and game history.
4. Observe agreed error/latency/worker-retry thresholds and query/cache health through a
   reviewed soak window. Compare representative preserved records. Resume scheduled writes
   at their independently reviewed digest only after functional checks pass.
5. Record outcome and artifacts. Any activation proposal is a new approval: then test named
   brackets, supported reasons/conflicts, preserved answers, six dimensions, disclosure and
   separate legality. Do not silently rewrite declarations or infer intent during activation.

### Rollback triggers and instructions

Authentication failure, lost/incorrect writes, unexplained FK errors, privacy regression,
failed migration, stuck startup or sustained unacceptable latency/error rate triggers stop/go
review. Do not continue merely because health returns 200.

- Presentation-only issue: retain current binary/schema and restart with active false;
  choose shadow mode explicitly. Do not delete v5 data.
- Binary issue with sound database: stop candidate writers/workers and keep scheduled jobs
  suspended. Retain the compatible v5 migrator digest and expanded head; select the validated
  **corrected v4.20.15** application digest. Confirm old chain is not wired into PreSync.
  Verify auth, collection/deck writes, active/retired account cleanup, public/API privacy and
  history before reopening traffic. Unchanged v4.20.14 still has the documented restrictions.
- Return: stop rollback writers, retain compatible migrator, restart validated v5 in legacy
  mode, compare legitimate rollback writes/answers/history and allow invalidated cache refresh.
  Restore scheduled operation only after verification. Activation still needs separate approval.

### Disaster recovery

For corruption or unrecoverable schema failure, stop all writers and preserve forensic
state. Restore the approved backup to a separately verified target, verify revision and
logical records, reconcile all legitimate writes since the recovery point, and only then
approve a connection switch. Record expected loss/replay decisions and rollback of that
switch. Database restoration is not ordinary binary rollback and must not silently discard
post-upgrade writes. The local proof used synthetic data, not production restore credentials.

### Post-deployment verification and approval record

Record actual application/migrator/scheduled digests, source/release versions, schema head,
backup identity, flags, test evidence, timestamps and responsible operator. Check health,
login/session behavior, private UI, cross-user API denial/public allowlist, collection and
imports, commander/share membership, declarations/answers, retirement/deletion/history,
legacy/v5 evidence freshness, bounded snapshots, background recovery and scheduled job
completion. Monitor errors and latency against the approved baseline. Stop on unexplained
differences. Obtain separate written activation approval after compatibility acceptance.

## Draft release records

- [v5.0.0 Chronicle draft](chronicle-v5.0.0.draft.json): review language/date before insertion
  into `app/data/chronicle.json` and the matching README release entry.
- [v4.20.15 Chronicle draft](chronicle-v4.20.15.draft.json): provisional rollback-only release
  metadata; no v5 feature claims. Version remains subject to owner release review.

Neither draft is installed in the runtime Chronicle. No release tags/images were published,
PR #186 was not merged, and no production deployment or global activation occurred.
