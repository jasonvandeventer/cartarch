# Commander bracket modernization — v5.0.0

Baseline: v4.20.14, 9eaf19f2784aac4a999abbd4d937d8236d7febdf.
Branch: feat/commander-brackets-v5.
Production publication requires explicit owner approval. No production tags or merges during isolated preparation.

## Ledger
- [x] Static audit of bracket service, schema, deck routes, refresh daemon, GC sync and GitOps configuration.
- [x] Inactive December 14 reference dataset committed.
- [x] Verify dataset tests and existing regression suite through PR CI (49341237267).
- [x] Validate additive snapshot schema and repository through CI (49352867486).
- [x] Implement pure evaluator, resolved decklist, composition-scoped intent and independent freshness/retry.
- [x] Define bounded evidence completeness, explicit limitations/conflicts, and conservative combo classification.
- [x] Implement opt-in preview, owner controls, archival and deletion cleanup.
- [x] DEV-010.2: canonical composition, versioned cache retry/fairness, reviewed evidence and assessment dimensions.
- [x] Add isolated read-only legacy/v5 comparison tooling with synthetic regression coverage.
- [x] DEV-010.3: bounded pagination, seven-day evidence aging, independent legacy recovery and synthetic comparison matrix.
- [x] DEV-010.4: import and compare six authorized development decks; correct live retrieval and preview defects.
- [x] DEV-010.5: reviewed material interactions, finite outcomes, legacy terminology and evidence presentation.
- [x] DEV-011: integrate the validated subsystem behind reversible activation without losing evidence distinctions.
- [x] Integrate private UI, preserve public/API compatibility, and define reviewed legality-overlay replacement.
- [ ] Rehearse fresh installation, upgrade and v4 rollback on expanded schema.
- [ ] Broader integration/rollback acceptance before activation (six-deck shadow comparison completed).
- [ ] Owner review and approval before production publication.

## Constraints
Keep legacy estimates and active GC rows readable by v4; do not overwrite declarations or historical findings. Keep one current legacy estimate per deck. No destructive migrations. Separate ruleset, GC list and engine versions. No network on read paths. Distinguish objective floor, uncertain combo/extra-turn intent and advisory signals. Brackets are matchmaking expectations, not format legality.

## Audit findings to address
- The legacy bracket service is marked deprecated but still active.
- GC list date alone is insufficient for freshness; include rules, categories, deck fingerprint and intent.
- Legacy seed fallback is incomplete; deterministic official dataset must be authoritative for v5.
- GC sync has no categories; use report-only comparison until a reviewed dataset is available.
- Failed bracket calculation after combo commit can be skipped forever; retry independently.
- Spellbook cache key conflates commander and main roles; separate them.
- Bracket signal gathering uses physical inventory rather than resolved shared-card decklist.
- Manual refresh can consume stale combo payloads.
- Multiple rows in legacy estimate table break assumptions in batched readers; use separate storage.
- Preserve account deletion, deck retirement, placeholder handling, performance and privacy.
- Production updater follows semver without explicit major constraint; main publishes dev; version tags publish production-eligible images.
- Production PreSync runs Alembic; rollback runbook leaves schema at head. Test actual old binary on expanded schema; primary automatic retraction is unverified.

## Verification
Official source: https://magic.wizards.com/en/news/announcements/commander-brackets-beta-update-december-14-2026
Existing PR CI uses verify.yml: lint, SQLite/Postgres suite, migration rehearsal, browser and built image. This initial PR adds only inactive data, tests and documentation; existing suite results are a compatibility baseline, not an exact unmodified baseline run. No live cluster or production database verification yet.

Standalone evaluator CI passed in run 49347539324. Snapshot storage is inactive; intent persistence, legacy archival, and runtime integration remain pending.

Shadow adapter implemented but not activated. It uses resolved deck membership and fresh local combo candidates; completeness stays false pending land-denial and extra-turn evidence integration. CI pending for this batch.

Shadow integration CI passed (49358712201). Added composition-scoped owner intent storage and conservative Oracle evidence candidates. Still inactive; full evidence coverage, owner controls, history archival, and daemon integration remain pending.

Intent/evidence CI passed (49363868998). Legacy replacement now archives snapshots; opt-in COMMANDER_V5_SHADOW worker traverses bounded pages and retries failures on the next traversal. Spellbook cache separates commander roles. CI pending; account deletion cleanup, UI activation and evidence completeness remain open.

Archive/worker CI passed (49369491914). Added opt-in read-only preview and composition-checked owner intent POST; hard deletion removes v5 data and soft retirement archives legacy evidence. Existing displays remain legacy outside preview. CI pending for this batch.

Preview CI passed (49373632502). Official article cross-checked: all 59 Game Changers and bracket thresholds match. Added dated Commander-only unban overlay and conservative named evidence for flat extra turns and mass land denial. Engine 2.1.0 invalidates old snapshots. Full detection remains provisional; overlay must be superseded by future official changes. CI pending.

Owner mandated actual Ruff execution before Python/configuration commits. See AGENTS.md and staged-tree .githooks/pre-commit. Both pinned lint and format checks must pass; API writes cannot bypass the policy. Gate bootstrap changes only: shell syntax and mock control-flow tests passed, real Ruff unavailable in the agent runtime. No Python changes in this commit.

## Evidence contract — engine 2.2.0

`complete` means the supported restriction assessment has sufficient evidence. It
never certifies format legality, overall strength, speed, Exhibition eligibility,
or suitability for a table. A supported floor remains useful when incomplete.

- Mechanical findings: categorized Game Changer counts, reviewed named land-denial
  effects, multiple copies of flat extra-turn effects, and Time Stretch establish
  floors independently of owner answers. Contradictory answers remain stored,
  surface conflicts, and prevent completeness; they cannot lower these floors.
- Owner intent: explicit Yes raises the applicable floor even without a detected
  candidate. No is an owner statement, not proof of absence. Unknown remains a
  limitation even when no candidate was found. All three answers must be reviewed.
- Conditional/incidental interactions: text matches only suggest review. Catastrophe's
  modal land destruction is contextual rather than automatically confirmed. Ral
  Zarek's ultimate and unplanned interactions do not establish extra-turn intent.
  Planned recurrence must be included in the owner's answer; unsupported recurrence
  engines remain outside coverage even if the owner answers No.
- Combo evidence: missing, stale (membership/role fingerprint mismatch), malformed,
  and fresh states are distinct. Validate every cached entry before trusting it.
  Two distinct present cards plus an infinite/game-winning outcome produce a
  candidate, never an automatic intentional-combo finding. Finite/unknown outcomes
  remain contextual and block completeness. Three-or-more-card lines do not establish
  the two-card restriction. Reduced Spellbook data is not exhaustive and omits some
  prerequisites/quantities; fresh means locally matching, not recently fetched.
- Contents: untracked decks have no floor. Completeness requires 100 positive resolved
  card quantities, a commander present in the list, and no pending rows. This is a
  structural coverage check, not singleton/color/commander-legality validation.
- Positive interaction coverage: ordinary named basics, creatures with explicitly
  empty Oracle text, and the small reviewed direct-effect set in evidence.py.
  Everything else, including missing Oracle text outside named coverage, is explicitly
  unsupported. Most real decks therefore remain incomplete. Owner answers and an
  empty combo result cannot override this limitation. Expand coverage only with
  interaction review and regression evidence; regex nonmatches never imply safety.

Intent composition aggregates resolved card names, target commander/main roles and
quantities, plus the commander identity and tracking state. Shared membership counts;
printing/finish/row splits with identical total quantities do not invalidate answers.
Quantity, membership, or commander changes do. Existing name-only intent fingerprints
are invalidated once by this contract change. The existing commander resolver supplies
anchor fallback; if its roles differ from the legacy combo producer, completeness is
blocked pending alignment rather than trusting the wrong cache context. No read-path
network request was introduced. Engine/version, evidence states, coverage and effective
answers participate in snapshot freshness. No schema changes are needed.

## Independent source audit — December 14, 2026

Both committed official URLs returned HTTP 200 via direct HTTPS downloads. The web
reader initially failed, so the full downloaded HTML was independently inspected.
The five official category lists were extracted and compared as sets: 17 disruption,
15 tutors, 11 resource advantage, 12 permanent fast mana, 4 combo pieces: all 59 match,
with no extras or omissions. Bracket names, GC limits (0/0/3/6/unlimited), fast-mana
limits (0/0/0/3/unlimited), setup-turn guidance, and land-denial/intent thresholds match.
The official ban announcement confirms both dated unbans. No dataset discrepancy found.

The source distinguishes intended two-card combos from incidental interactions; it
is not limited to infinite outcomes. Multiple flat extra-turn effects and planned
recurrence differ from conditional ultimates. The implementation previously treated
all two-card payloads alike and ignored repeated copies of the same extra-turn card;
this batch corrects those discrepancies. The narrow supported outcome vocabulary is
an implementation limitation, not a new official rule. Bracket 2 remains a computation
baseline, not a claim that thematic Bracket 1 is unavailable.

Sources: [bracket update](https://magic.wizards.com/en/news/announcements/commander-brackets-beta-update-december-14-2026),
[ban announcement](https://magic.wizards.com/en/news/announcements/commander-banned-and-restricted-december-14-2026).

## Separate pre-existing schema drift (not changed)

The isolated environment's existing `baseline-schema-check.log` reports drift in nine
non-v5 tables. This is baseline evidence, not a newly executed schema comparison:

| Table | Reported difference |
| --- | --- |
| audit_scans | card_id foreign key definition |
| commander_global_stats | fetched_at / created_at timestamp types |
| deck_play_profiles | created_at / updated_at timestamp types |
| deck_sim_results | created_at / updated_at timestamp types |
| game_live_states | game_id unique constraint / index representation |
| game_sessions | started_at / created_at nullability |
| live_action_conflicts | created_at nullability |
| showcase_location_sources | added_at nullability |
| wishlist_shares | created_at timestamp type |

No migration, model or schema repair for these differences belongs to this batch.

## Development checkpoint — evidence batch

Starting commit: `e7bfebee3a6e4d4db3fd63e1db9f1d0d3ec63c79` on
`feat/commander-brackets-v5`. Engine 2.2.0 remains opt-in; no migrations or activation
changes. Implementation diff identity (`git diff --cached --binary -- app tests`,
SHA-256): `50a8406abfc7c21124b03e80404d2bcfb32179e3b9fad5fb22c198f5ced40909`.
This identity excludes this checkpoint document to avoid a self-referential hash.

Validation uses `.venv/bin/python` 3.12.13. The local validation wrapper removes
inherited database URLs, assigns temporary application data, and checks the PostgreSQL
URL is exactly backend PostgreSQL, host `127.0.0.1`, port `55432`, database
`cartarch_test` before running any test. Credentials are not logged. SQLite and
browser fixtures use disposable temporary SQLite databases.

- Ruff 0.15.15: actual `.venv/bin/ruff check .` and
  `.venv/bin/ruff format --check .` passed (exit 0; 368 Python files formatted).
- Targeted SQLite: 83 passed, exit 0 (dataset, all v5 modules and combo refresh).
- Full SQLite: 2218 passed, 4 skipped, exit 0.
- Full PostgreSQL: 2221 passed, 1 skipped, exit 0 (608.56 seconds).
- Targeted PostgreSQL: 53 passed, exit 0 (completeness, retry, shadow, repository,
  intent, preview and combo refresh).
- Browser: `PYTHON=.venv/bin/python npm run test:browser` through the isolated
  wrapper, exit 0; Chromium and Firefox, 18 new preview checks each at 390/1400px,
  plus the existing browser regressions and 9 Python fixture tests.
- Added 32 pytest cases: 30 completeness/cache/intent/mechanics/preview cases and
  two post-write failure/rollback/retry cases (Python error and database error).
- Complete implementation diff reviewed for correctness, privacy, input validation,
  unintended activation and schema changes. `git diff --check` and pre-commit
  configuration validation passed. Effective hooks path remains `.githooks`.

Initial sandbox route-test attempts were interrupted (exit 130) after stalling;
the outside-sandbox isolated runs above passed. The first browser attempt failed
(exit 1) because the temporary wrapper resolved the venv Python symlink to the base
interpreter; retaining the venv path fixed the runner without a repository change.

Next batch: expand reviewed interaction coverage and align commander-role resolution
with combo generation, retaining explicit uncertainty. Then validate shadow comparisons,
public/API integration, and the actual v4 binary on the expanded schema before any
separate activation proposal. The nine-table baseline drift remains separate work.

Exact test commands (the wrapper is a local, untracked validation helper):

```sh
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest -q tests/test_commander_2026_12_14_ruleset.py tests/test_commander_v5_evaluator.py tests/test_commander_v5_completeness.py tests/test_commander_v5_shadow.py tests/test_commander_v5_refresh.py tests/test_commander_v5_preview.py tests/test_commander_v5_intent.py tests/test_commander_v5_repository.py tests/test_commander_v5_legality_evidence.py tests/test_combo_refresh.py
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest tests/ -q --tb=short -o faulthandler_timeout=60
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest -q tests/test_commander_v5_completeness.py tests/test_commander_v5_refresh.py tests/test_commander_v5_shadow.py tests/test_commander_v5_repository.py tests/test_commander_v5_intent.py tests/test_commander_v5_preview.py tests/test_combo_refresh.py --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest tests/ -q --tb=short -o faulthandler_timeout=60
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite npm run test:browser
PATH="$PWD/.venv/bin:$PATH" .venv/bin/pre-commit run --all-files
```

The all-files pre-commit suite passed (Ruff check, Ruff format, deptry), exit 0.
Its initial sandbox attempt exited 3 because the existing cache lock was read-only;
the outside-sandbox retry succeeded without bypassing any check.

## DEV-010.2 — evidence reliability (engine 2.3.0, cache input contract 3)

This section supersedes the engine 2.2.0 commander-role mismatch limitation above.
V5 remains opt-in. No schema, deployment, publishing, or global activation change.

### Canonical membership and cache reliability

`resolve_deck_composition` is the input contract for shadow evaluation, Spellbook
requests, cache fingerprints and freshness checks. Target-owned explicit commander
roles take precedence over commander anchors; anchors support partners and shared
commanders without borrowing the source deck's role. Anchors absent from membership
remain identity evidence but are not invented as played cards. Untracked/retired
lists provide no played membership. Quantities aggregate by name and target role,
so printing/finish splits do not matter. Nonpositive quantities never contribute
mechanical findings and prevent structural completeness. Quantity, commander identity, membership,
pending/missing state and tracking state participate in the versioned fingerprint.
The deck-list reader batches anchors to retain its constant-query regression budget.

Contract 3 invalidates old incompatible cache inputs and old composition-scoped owner
answers once. Saved declarations and previous evidence are retained. The memory cache
also includes quantities and roles. Spellbook receives explicit quantities, and parsed
results retain physical card requirements and whether additional templates are required.
Two names requiring three physical cards do not become an unconditional two-card line.

A valid empty `included` array is evidence; missing objects/lists, invalid entries,
invalid quantity maps, inconsistent matching-fingerprint membership, and invalid JSON
are not. Validation happens before persistence and on cache reads. Malformed matching
fingerprints retry. Failure preserves the previous payload, fingerprint and timestamp.
Attempts, including failures, are bounded; a rotating process-local cursor advances
past failures so subsequent decks are visited. Cursor state resets on process restart.
The existing idle retry interval still applies when a batch has no successful refresh.

### Reviewed sources and bounded interaction coverage

Revisited the [official December 14 update](https://magic.wizards.com/en/news/announcements/commander-brackets-beta-update-december-14-2026):
intent and incidental interactions remain distinct; flat extra turns and planned
recurrence differ from conditional effects. No threshold/dataset correction was needed.

Audited all 1,360 public Spellbook feature records through the paginated
[features API](https://backend.commanderspellbook.com/features/?limit=100), following
`next` until null. Reviewed its [feature model](https://github.com/SpaceCowMedia/commander-spellbook-backend/blob/838b71bbd9a008d05ac3c72c598ce8d3d226ba43/backend/spellbook/models/feature.py)
and [matching response](https://github.com/SpaceCowMedia/commander-spellbook-backend/blob/838b71bbd9a008d05ac3c72c598ce8d3d226ba43/backend/spellbook/views/find_my_combos.py)
at commit `838b71bbd9a008d05ac3c72c598ce8d3d226ba43`. The feature statuses distinguish
utility/helper/contextual/standalone roles; they do not themselves establish infinity
or a deterministic win. The source matcher uses card quantities and commander requirements.
Initial guessed upstream paths returned 404; the repository tree resolved the correct paths.

`app/data/commander/evidence-2026-12-14.json` records 13 reviewed outcome labels and
16 Oracle card snapshots, including IDs, exact text and source URLs. The complete
feature-download digest is recorded there. Reproduce the card review with Scryfall's
`GET /cards/named?exact=<name>` for each recorded name, comparing `oracle_id`,
`oracle_text` and `type_line`; no such requests run on application read paths.

| Reviewed evidence | Interpretation |
| --- | --- |
| Specific infinite mana/draw/damage/turn labels | Infinite candidates, still subject to prerequisites and owner intent |
| Win the game | Winning candidate; prerequisites still apply |
| Future-turn/upkeep wins | Conditional, not immediate deterministic wins |
| Near-infinite output and finite mass reanimation | Finite context, not automatically prohibited |
| Draw the game or unreviewed labels | Unknown mechanism; never infer infinity from the label |
| Time Warp / Time Stretch / Savor the Moment / Temporal Mastery | Flat effects; multiple copies/effects and multiple-turn grants retain mechanical floors |
| Walk the Aeons / Nexus of Fate | Flat effect plus possible recurrence; repetition requires context/resources |
| Ral Zarek / Expropriate | Conditional effects; no automatic multiple-turn intent |
| Eternal Witness / Archaeomancer / Regrowth | Reviewed recurrence candidates; combined with extra turns, coverage remains partial |
| Armageddon / Decree of Annihilation / Sunder | Confirmed denial, regardless of a contradictory owner answer |
| Catastrophe / Winter Orb | Modal/conditional denial context, requiring intended-use context |

Exact reviewed labels replace broad infinite-prefix classification. The historical
`Infinite mana` label remains an explicit compatibility candidate. Other unreviewed
labels remain unknown, including plausible winning phrases absent from the reviewed
vocabulary. This corpus is selected for specific mechanical distinctions, not an
allowlist declaring arbitrary cards universally safe. Ordinary cards require no
manual card-by-card classification. Broad Oracle matches remain candidates only.

### Assessment dimensions and comparison

The preview now exposes six dimensions independently: mechanical findings, owner
intent, combo evidence, interaction coverage, declared-bracket conflict, and the
separate status of format legality. Reviewed interaction coverage can coexist with
missing cache evidence. A partial assessment can still establish a supported minimum
and known declaration conflict. No-known-conflict never means fully compatible;
untracked contents have unavailable mechanics and unknown declaration compatibility.
The legacy boolean remains a bounded summary, not comprehensive verification.

`app/brackets/comparison.py` reads the saved legacy assessment and current v5 inputs
without persisting either. `scripts/compare_commander_v5.py` exposes it as JSON:

```sh
# Load DATABASE_URL from the isolated local configuration without printing it.
# Select only synthetic or explicitly owner-authorized imported development lists.
.venv/bin/python scripts/compare_commander_v5.py --user-id USER_ID --deck-id DECK_ID
```

The CLI accepts only PostgreSQL `cartarch_dev` or `cartarch_test` at
`127.0.0.1:55432`, rejects connection query overrides, requires explicit deck/owner
selection, disables autoflush and opens a database-enforced read-only transaction.
It reports previous assessment, new minimum, current legacy/v5 Game Changer differences,
mechanical and combo findings, intent conflicts, limitations and reasons for changes.
Historical legacy card names can be truncated, so GC differences explicitly compare
current active legacy membership, not a fabricated historical reconstruction.
The PostgreSQL integration test actually executes the CLI against a synthetic deck.

### Remaining limits

- Broader interaction coverage and prerequisites remain incomplete; reviewed individual
  effects do not prove all cross-card interactions. Conditional effects stay contextual.
- Freshness means matching local inputs, not recent upstream data. Responses advertising
  another page are rejected rather than persisted partially; pagination beyond the
  upstream default 1,000 variants remains follow-up work. Old useful evidence survives.
- The worker's attempt budget is bounded, but traversal still loads the deck list;
  large-scale batching/performance measurement remains development acceptance work.
- Nine-table pre-existing schema drift remains recorded separately and unchanged.
  No migration rehearsal, actual v4-binary rollback, production access or activation
  was performed in this batch.
- Next: finish paginated evidence retrieval and evaluate a representative authorized
  development comparison corpus before proposing broader coverage or activation.

### DEV-010.2 development checkpoint

Starting commit: `c8c8656aa0982fbc9175732cf48a131e5dff30e1`.
Implementation diff identity (`git diff --cached --binary -- app tests scripts`,
SHA-256): `cd2fac309dc49bacda032f3e446a4aabf209e3c1bf3b1a40eeb31738eca03c00`.
This excludes the checkpoint document to avoid a self-referential hash.

Actual validation on Python 3.12.13 with the same isolated wrapper documented above:

- Ruff 0.15.15: `.venv/bin/ruff check .` and `.venv/bin/ruff format --check .`,
  both exit 0; 372 Python files already formatted.
- Targeted SQLite: 89 passed, 1 skipped, exit 0.
- Full SQLite: 2257 passed, 5 skipped, exit 0 (74.41 seconds).
- Targeted PostgreSQL: 99 passed, exit 0, including the actual read-only CLI on a
  synthetic deck. All PostgreSQL runs targeted only `cartarch_test` on `127.0.0.1:55432`.
- Full PostgreSQL: 2261 passed, 1 skipped, exit 0 (633.35 seconds).
- Browser suite: exit 0 in Chromium and Firefox; 24 preview checks per engine
  at 390/1400px, plus all existing browser checks and 9 Python fixture tests.
- Added 40 pytest cases (one PostgreSQL-only CLI case) and 12 additional browser
  assertions for separate dimensions and known conflicts (48 preview checks total).
- Pre-commit all-files: exit 0 (Ruff lint/format and deptry). Hook configuration
  remains `.githooks`; no bypass or weakening. Complete diff reviewed for ownership,
  validation, transaction behavior, no read-path network calls, and scope boundaries.

Exact final test commands:

```sh
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest -q tests/test_commander_v5_reliability.py tests/test_commander_v5_completeness.py tests/test_combo_refresh.py tests/test_gc_sync.py tests/test_list_decks_golden.py --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest tests/ -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest -q tests/test_commander_v5_reliability.py tests/test_commander_v5_completeness.py tests/test_commander_v5_refresh.py tests/test_commander_v5_shadow.py tests/test_commander_v5_repository.py tests/test_combo_refresh.py tests/test_gc_sync.py tests/test_list_decks_golden.py --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest tests/ -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite npm run test:browser
PATH="$PWD/.venv/bin:$PATH" .venv/bin/pre-commit run --all-files
```

Intermediate validation: the first targeted run exited 1 on eight old expectations
for malformed/stale precedence and newly reviewed conditional effects. Those fixtures
were updated to the explicit new contract. A Ruff pass caught a missing test import,
which was fixed. Two in-progress full PostgreSQL runs were interrupted (exit 130)
to incorporate review findings: independent coverage/null metadata handling, then
zero-quantity mechanical evidence. These interrupted runs are not counted as passes.

## CI #1239 — scoped comparison test endpoint correction

Starting commit: `84e862f18c6d788cbb99a74068028bfb9f9070b5`.
[Failed workflow 49443613854](https://github.com/jasonvandeventer/cartarch/actions/runs/49443613854)
reported 2260 passed, 1 failed, 1 skipped in PostgreSQL. Its comparison CLI subprocess
rejected the Actions service at port 5432; local validation used port 55432. Ruff,
SQLite and migration rehearsal passed. This was an endpoint configuration mismatch,
not an assessment failure.

The local CLI boundary remains PostgreSQL `cartarch_dev` or `cartarch_test` at
`127.0.0.1:55432`. A narrowly scoped exception requires all of:

- `GITHUB_ACTIONS=true`;
- `CARTARCH_COMPARISON_CI_TEST=1`, set only in verify.yml's PostgreSQL suite step;
- PostgreSQL `cartarch_test` at exactly `127.0.0.1:5432`;
- a parsed URL identical to `TEST_DATABASE_URL`, with no connection query parameters.

These markers are an explicit test opt-in, not proof of infrastructure identity.
The test runner must provision an isolated instance. Remote hosts, production/development
names on port 5432, other ports and unsafe query overrides remain rejected even with
both markers. The read-only transaction, owner/deck selection and existing integration
test are unchanged. No assertion was weakened and the PostgreSQL integration was not skipped.

Added 17 endpoint regression cases. Targeted runs include the existing subprocess
integration test, using both the normal local test service and a newly created
disposable PostgreSQL 18 container matching CI at loopback port 5432. Before any connection,
verified the port was unused, then verified the new container ID, audit label, exact
loopback binding, fresh anonymous storage and database name. Removed the disposable
container after validation. No existing port-5432 service was accessed.

Validation results and exact commands are recorded below. DEV-010.3 remains deferred
until the corrective commit's independent CI gate passes. No application behavior,
schemas, activation, production access, release tags or publishing changes belong to this fix.

Corrective implementation diff SHA-256 (`git diff --cached --binary -- scripts tests
.github/workflows/verify.yml`, excluding this ledger):
`e294dbd75f16e0534931e22f0a81881b769196bc62841f2d8f29f052da68419b`.

- Ruff 0.15.15: whole-tree lint and formatting passed, exit 0 (373 Python files).
- Targeted SQLite: 56 passed, 1 skipped, exit 0.
- Targeted local PostgreSQL: 57 passed, exit 0 (8.12 seconds).
- Disposable CI PostgreSQL reproduction: 57 passed, exit 0 (7.89 seconds), including
  the originally failing CLI integration test with the CI environment configuration.
- Full SQLite: 2274 passed, 5 skipped, exit 0 (77.90 seconds).
- Full local PostgreSQL: 2278 passed, 1 skipped, exit 0 (608.69 seconds), using only
  `cartarch_test` at `127.0.0.1:55432`.
- All-files pre-commit: Ruff lint/format and deptry passed, exit 0.
- Complete corrective diff reviewed; whitespace checks passed; `.githooks` remains enabled.

Exact validation commands (untracked local wrappers isolate and validate endpoints;
the CI wrapper additionally verifies the disposable container identity before testing):

```sh
.venv/bin/ruff --version
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest -q tests/test_comparison_endpoint.py tests/test_commander_v5_reliability.py --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest -q tests/test_comparison_endpoint.py tests/test_commander_v5_reliability.py --tb=short
.venv/bin/python /tmp/cartarch-ci-1239-validate.py .venv/bin/pytest -q tests/test_comparison_endpoint.py tests/test_commander_v5_reliability.py --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest tests/ -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest tests/ -q --tb=short
PATH="$PWD/.venv/bin:$PATH" .venv/bin/pre-commit run --all-files
```

No local browser rerun: templates and JavaScript did not change. Independent PR CI
also exercises browser/image checks and migration rehearsal before this correction
can unblock DEV-010.3. Nine-table baseline schema drift remains untouched.

## DEV-010.3 — retrieval, aging, recovery and synthetic acceptance

Starting commit: `5ef9eacff9e2385623d53d927a37e59bcb0eb512`.
The prerequisite [CI #1240](https://github.com/jasonvandeventer/cartarch/actions/runs/49448624623)
passed both database jobs and image/browser checks. The comparison CLI's local and
explicit CI endpoint guards remain unchanged and their regression coverage is retained.
Engine 2.4.0 remains opt-in. No schema or activation changes.

### Retrieval contract

Re-read the upstream [find-my-combos view at the reviewed commit](https://github.com/SpaceCowMedia/commander-spellbook-backend/blob/838b71bbd9a008d05ac3c72c598ce8d3d226ba43/backend/spellbook/views/find_my_combos.py).
POST delegates to the same limit/offset paginator as GET, using the submitted deck
on every page. Counts include all six result groups, not just included variants.
The initial web reader was inaccessible; direct HTTPS retrieval succeeded.

- Reuse identical canonical main/commander quantities on every POST. Continuations
  must resolve to the exact HTTPS Spellbook host/path with only numeric limit/offset,
  contiguous offsets, no credentials/fragments, and no redirects.
- Require count/next metadata, stable total counts and correctly shaped groups.
  Complete collection is required before publishing to memory or the database.
  Identical included-variant IDs are deduplicated; conflicting IDs, loops, missing
  included-variant identities on any page, malformed pages, count mismatches and failures
  abort retrieval.
- Bound retrieval to 20 pages, 20,000 variants and 16 MiB total response bytes.
  Require identity encoding to avoid decompression expansion. `read1` checks available
  bytes against a 120-second budget, so a trickling response cannot evade the clock
  by never filling a chunk. Each socket operation has at most a 30-second timeout
  (reduced to the remaining budget before each request); an in-flight read can exceed
  the budget by at most that timeout. Oversized/slow results remain unverified.
- Honor numeric and HTTP-date Retry-After on 429/503 with a global cooldown of at
  least 60 seconds. Other failures get a 60-second composition-specific cooldown.
  No sleeps hold the worker on a rate-limited deck. Retry bookkeeping is capped at
  128 keys; successful-result memory caching is capped at 32 entries and 2 MiB of
  serialized payload, with the existing one-hour TTL. Larger successful results
  can be persisted without being retained in memory. Python object overhead is
  additional but bounded by these entry, byte and variant limits.
- Any failed page leaves previous persisted payload, fingerprint and timestamp intact.
  Cooldowns and traversal cursors are process-local and reset on restart; persistent
  scheduling and multi-worker coordination remain future scaling work.

### Freshness and independent recovery

`SPELLBOOK_CACHE_MAX_AGE_DAYS` defaults to 7. Accepted integer overrides are 1–30 days;
invalid values fall back to 7, never unlimited freshness. Exactly the age boundary
is expired. Missing/invalid/future timestamps are also expired. Status precedence is
malformed, composition-stale (`stale`), age-expired (`expired`), fresh; absent rows are
missing. Valid old evidence stays available as history. V5 consumes only fresh evidence,
so expiry prevents completeness while confirmed mechanical findings remain visible.
The list reader and detail/preview paths use the same freshness rules without network
requests; existing flat-query list performance tests pass. Stale UI wording no longer
promises a refresh within minutes or attributes every stale result to a deck edit.

Legacy assessments retry independently when missing, invalid, on the wrong rule version,
or older than the successful combo result. Fresh combo evidence is reused without another
upstream request. Estimate timestamps now use explicit UTC microsecond precision instead
of SQLite's second-resolution default, preventing endless false recovery loops. A failed
estimate transaction rolls back its changes while leaving the already committed combo
evidence intact. Existing historical archival behavior remains in the same transaction.
The rotating, bounded-attempt worker still advances past failures to subsequent decks.

### Comparisons and integrity review

[Synthetic comparison report and six-deck import procedure](commander-v5-synthetic-comparisons.md)
records 28 expected-versus-observed scenarios, including all requested categories.
Expectations are explicit fixture constants derived from the official restriction
thresholds, not generated by the evaluator. Tests persist a synthetic legacy assessment,
then compare read-only without writing a v5 evaluation. Reports include legacy/new minima,
Game Changer differences, mechanical/combo findings, conflicts, dimensions and limitations.
The future six-deck procedure requires owner-supplied exports and explicit local IDs;
no real decklists or production data were retrieved.

Two integrity issues were corrected: multi-card engines now remain explicit contextual
coverage gaps, and baseline Bracket 2 alone cannot establish a conflict with an Exhibition
declaration. A conflict requires a supporting restriction finding. Exhibition suitability
remains outside this restriction calculator. All six dimensions stay independent and
format legality stays separate. Ordinary unsupported cards require no manual classification.
The reviewed evidence corpus now participates directly in snapshot fingerprinting.

Revalidated the downloaded 1,360-feature snapshot against its committed SHA-256 and
all 13 reviewed outcome IDs/names/statuses. Re-fetched all 16 card snapshots from public
Scryfall exact-name endpoints: name, oracle_id, oracle_text and type_line all matched.
No reviewed coverage was expanded. Python requests was rejected by the public source;
curl succeeded. No application read path gained network access.

### DEV-010.3 validation checkpoint

Implementation diff SHA-256 (`git diff --cached --binary -- app tests`, excluding
documentation to avoid self-reference):
`73d72f66908b8e123e3ff54836b741c37ba2a50325027bbcece082cec9213907`.
Complete proposed diff reviewed for ownership, endpoint safety, bounded retrieval,
transaction behavior, evidence interpretation and unintended activation or schema changes.

- Ruff 0.15.15: whole-tree lint and format checks passed; 376 Python files formatted.
- Targeted SQLite: 180 passed, 1 skipped, exit 0 (4.37 seconds).
- Targeted PostgreSQL: 181 passed, exit 0 (44.37 seconds), including the comparison CLI.
- Full SQLite: 2348 passed, 5 skipped, exit 0 (80.69 seconds).
- Full PostgreSQL: 2352 passed, 1 skipped, exit 0 (637.85 seconds), only on
  `cartarch_test` at `127.0.0.1:55432`.
- Chromium/Firefox browser suite: exit 0; 30 preview checks per engine at 390/1400px
  (60 total), plus all existing browser checks and 9 Python fixture tests.
- Added 74 pytest cases (46 retrieval/recovery/integrity and 28 synthetic comparisons)
  and 12 additional browser assertions across both engines/viewports.
- All-files pre-commit Ruff/deptry passed, exit 0. Hooks remain `.githooks`.

Exact validation commands use the existing untracked wrapper, which checks PostgreSQL
is only `cartarch_test` at `127.0.0.1:55432` and does not print credentials:

```sh
.venv/bin/ruff --version
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest -q tests/test_commander_v5_retrieval.py tests/test_commander_v5_comparisons.py tests/test_commander_v5_reliability.py tests/test_commander_v5_completeness.py tests/test_combo_refresh.py tests/test_gc_sync.py tests/test_list_decks_golden.py tests/test_comparison_endpoint.py --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest -q tests/test_commander_v5_retrieval.py tests/test_commander_v5_comparisons.py tests/test_commander_v5_reliability.py tests/test_commander_v5_completeness.py tests/test_combo_refresh.py tests/test_gc_sync.py tests/test_list_decks_golden.py tests/test_comparison_endpoint.py --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest tests/ -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest tests/ -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite npm run test:browser
PATH="$PWD/.venv/bin:$PATH" .venv/bin/pre-commit run --all-files
```

Intermediate checks found and fixed import ordering, a legacy display-key mismatch,
the old expectation that an assessment older than its cache needed no recovery, and
missing metadata in the new synthetic legacy-list fixture. A final format check caught
one long explanatory string; formatting was applied without changing behavior. Final
review tightened missing-ID validation on single-page upstream results and added five
regressions. The in-progress full PostgreSQL run was interrupted (exit 130), then full
SQLite/PostgreSQL validation restarted on the corrected tree. The interrupted run is
not counted as a pass.

Remaining limits: Spellbook does not provide a transactional snapshot across pages;
stable counts/IDs cannot prove no concurrent upstream change. Retrieval beyond budgets
is safely unavailable rather than complete. The corpus is bounded and no current evidence
certifies every possible interaction, overall power or format legality. Age is measured
from local successful retrieval/persistence, not upstream publication; an in-memory hit
can be up to one hour old. No real owner comparisons, v4-binary rollback rehearsal,
global activation or production deployment occurred. Nine-table schema drift is unchanged.
Next: execute the authorized six-deck procedure after owner exports are supplied, then
review remaining coverage and integration/rollback acceptance before proposing activation.

## DEV-010.4 — real-deck acceptance and live retrieval correction

Starting commit: `cde2354564f031b829b3ec65aaa67403f8cddf24` on
`feat/commander-brackets-v5`. Clean preflight; AGENTS.md, this ledger and the
synthetic comparison/import procedure read. Python 3.12.13, Ruff 0.15.15 and
executable `.githooks/pre-commit` verified. Prerequisite
[CI #1241](https://github.com/jasonvandeventer/cartarch/actions/runs/49457463356)
completed successfully. An initial missing-export preflight was superseded when
all six owner-supplied files became available.

The development application process predated DEV-010.3 and was restarted only on
`127.0.0.1:18080`, preserving isolated configuration. Health passed. `/version`
reports Chronicle `v4.20.14`, not the Git SHA; restart provenance is retained
outside Git. Exact PostgreSQL URLs and read-only current-database queries verified
`cartarch_dev` and `cartarch_test` at `127.0.0.1:55432`, without printing credentials.
Existing opt-in shadow behavior was preserved; v5 was not globally activated.

### Imports and evidence

Six exports each contain 100 cards. All supplied names, set/collector identifiers,
finishes, quantities and explicit commander/partner designations resolved through
supported import APIs with zero invalid rows. Source hashes and post-import
membership counters matched. The initially empty development collection now has
600 exported card slots in 556 inventory membership rows and 547 reused canonical
printing records, under a separate local acceptance account. Explicit commander
roles and anchors agree. Deck IDs, source hashes and private reports are outside
Git. Decks remained untracked until source validation and controlled evidence
retrieval; they are now tracked. No production data was retrieved.

All six initial Spellbook lookups failed safely without caching empty evidence.
Live responses exposed two defects missed by synthetic fixtures: the JSON renderer
uses camelCase group names, and the default paginator returns `count: null`.
The previous DEV-010.3 assertion that an integer count is required is superseded.
Verified at upstream revision `838b71bbd9a008d05ac3c72c598ce8d3d226ba43`:

- [CustomPagination](https://github.com/SpaceCowMedia/commander-spellbook-backend/blob/838b71bbd9a008d05ac3c72c598ce8d3d226ba43/backend/backend/pagination.py)
  defaults to no count query and emits a continuation whenever a page fills its limit.
- [Settings](https://github.com/SpaceCowMedia/commander-spellbook-backend/blob/838b71bbd9a008d05ac3c72c598ce8d3d226ba43/backend/backend/settings.py)
  select CamelCaseJSONRenderer. The previously reviewed view partitions the paginated
  variants into six groups.

The client now counts camelCase or snake_case partitions, rejects ambiguous aliases
and malformed groups, requires all groups in uncounted mode, validates terminal
page size/continuation consistency, and rejects count-mode changes across pages.
Integer-count consistency remains enforced. Canonical POST bodies, exact trusted
endpoint checks, redirect rejection, response/page/time/memory budgets, cooldowns
and publish-only-complete evidence behavior remain intact. Database endpoint and
read-only comparison guards are unchanged.

Corrected retrieval returned valid current evidence for all six decks, including
valid empty responses. Raw normalized responses are private. Nine HTTP regression
cases cover counted/uncounted camelCase pagination, empty success, missing/ambiguous/
malformed groups, truncated completion, premature continuation and count-mode changes.
No deck exports or private deck compositions were added to tests.

### Acceptance findings

The supported reference-data seed populated previously empty local legacy tables:
five rules, 59 public Scryfall Game Changers and twelve automatic tags. Initial
assessments were retained; six reconstructed local legacy estimates were then saved
using existing combo evidence without redundant upstream requests. They are not
historical production assessments. The owner supplied historical brackets separately;
these were not silently converted to current v5 declarations.

Private deliverables include source/import validation, six-deck comparison matrix,
all six evidence dimensions, separate cached-metadata legality checks, owner question
and answer record, contextual engine analysis and discrepancy/correction recommendations.
Two material owner answers were saved against exact current composition fingerprints;
all other unanswered intent fields remain unknown. No card-by-card ordinary-card
questionnaire was imposed.

All six assessments remain partial. Confirmed Game Changer minimums remain visible;
B2 results are lower bounds, not downgrade recommendations. Current legacy and v5
Game Changer membership agrees for these imported decks. Finite amplification must
not become a prohibited intentional infinite combo. Multiple detected multi-card
variants do not establish the owner's primary win condition. A commander engine's
nontoken death condition must not be erased when analyzing token copies or recursion.
Selective targeted land removal remains contextual; a negative owner answer would
not override a confirmed mechanical restriction.

Outstanding issues: sparse reviewed coverage includes many ordinary cards; some
upstream near-infinite outcome labels remain conservatively unknown; empty Spellbook
results are not exhaustive interaction proofs; legacy displayed bracket can disagree
with its floor and its combo-count wording can overstate intent. These are documented
without expanding this correction into a legacy redesign. Format checks found no
size, color-identity, singleton or cached Commander-legality issues; they remain
separate from bracket classification and are not comprehensive fresh rules certification.

The pre-existing nine-table schema drift remains separately recorded and untouched.
No schemas, application JavaScript, activation flags or database safety guards changed.
The preview contextual-results heading incorrectly described multi-card engines as
two-card interactions; it now explicitly covers finite, conditional, unknown and
multi-card results. The route-rendering regression and Chromium/Firefox preview
checks cover this wording with a synthetic three-card interaction.

### Validation checkpoint

Implementation/test diff SHA-256 (excluding this ledger):
`96e2b74044a57260c0b47b30234815739f73b7adb176d02e3ad4ee70a28765bb`.

- `.venv/bin/ruff --version`: 0.15.15; `.venv/bin/ruff check .` and
  `.venv/bin/ruff format --check .`: both exit 0, 376 files formatted.
- Targeted files: `tests/test_commander_v5_retrieval.py`,
  `tests/test_commander_v5_reliability.py`, `tests/test_commander_v5_completeness.py`.
  SQLite: 124 passed, 1 skipped; PostgreSQL: 125 passed; both exit 0.
- Full SQLite `pytest tests/ -q --tb=short`: 2,357 passed, 5 skipped, exit 0.
- Browser `npm run test:browser`: exit 0; nine fixture tests, 72 Commander preview
  checks across Chromium/Firefox, 52 general browser assertions, plus game setup,
  commander art/partners, token faces/shared stock and ratings checks passed.
- Commands used `/tmp/cartarch-v5-validate.py sqlite|postgres` to supply isolated
  environments. PostgreSQL is restricted to `cartarch_test` at `127.0.0.1:55432`.
  Existing local/CI endpoint and read-only CLI regression coverage was retained.
- One sandboxed SQLite run stalled and was interrupted (130); the unsandboxed
  isolated rerun passed. An earlier full PostgreSQL run was interrupted (130) to
  restart against the additional preview correction; neither interrupted run is
  counted as a pass. Final full PostgreSQL: 2,361 passed, 1 skipped in 638.93s,
  exit 0, against the complete proposed implementation.
- Complete implementation, test and documentation diff reviewed for safety,
  correctness and scope. `git diff --check` passed. Mandatory hooks remain enabled.
  Direct execution of `.githooks/pre-commit` on the staged implementation exited 0:
  staged-tree pinned Ruff checks, pre-commit Ruff lint/format and deptry all passed.
  Private execution logs and deck reports remain outside Git.

Application-wide activation is not recommended yet. Next: address evidence presentation,
review finite outcome vocabulary and contextual engine coverage, reconcile legacy
comparison semantics, then complete integration and rollback acceptance before any
separate activation proposal.

## DEV-010.5 — classification accuracy and evidence presentation

Starting commit `bece6294aeb02873e606c7f0a18f1daef8e1b2f8`, feature branch only.
AGENTS.md, the full ledger and all retained private DEV-010.4 reports/answers were
read. Preflight tree was clean, Ruff 0.15.15 and `.githooks` verified. Independent
CI #1242 passed all three jobs, as confirmed by the owner. Engine 2.5.0 remains
opt-in; no composition-contract, schema, declaration, activation or deployment change.

### Reviewed sources and classification boundaries

Independently fetched 21 selected public Scryfall exact-name records, all 1,360
Spellbook feature records, and two public variants. The added card snapshots match
name, Oracle ID/text, type line and source URL. All 19 committed outcome records
match the downloaded feature IDs, names, statuses and uncountable flags. The full
feature snapshot SHA-256 is
`e3b8c89337a1b8acf4e1fbc79081626908201519f1e7b034e58c3bce1c344ca2`.
A Scryfall 429 caused the initial fetch to stop; incremental saving and bounded
curl retries completed it. No application read path gained network requests.

Public reproducible sources:
- Scryfall `https://api.scryfall.com/cards/named?exact=<card name>`; exact public
  card URLs and Oracle snapshots are in `app/data/commander/evidence-2026-12-14.json`.
- [Spellbook features](https://backend.commanderspellbook.com/features/?limit=100),
  following trusted `next` links to completion.
- [Finite amplification](https://commanderspellbook.com/combo/1883-4772/) and
  [repeatable Food interaction](https://commanderspellbook.com/combo/2590-4321/);
  public API `/variants/<id>/` retains notable setup and initial card states.

Six exact reviewed labels were added: near-infinite creature tokens and creature
ETB are finite output descriptions; infinite draw/death triggers and creature
ETB/tokens are infinite output candidates. No prefix/keyword inference was added.
Unknown labels remain unknown, helper/standalone status does not prove a win, and
outcome magnitude/variant count never supplies v5 owner intent. Mixed outcomes stay
separate. Three-or-more-card lines stay contextual regardless of their output labels.

Twenty-one card-context notes and four fully specified interaction chains were
added. Matching requires every required card with positive quantity and matching
reviewed Oracle text/type, not merely two names from part of a chain. These records
are explicitly `context_only`: they do not remove cards from unsupported coverage,
create mechanical floors, or certify every interaction involving those cards.

The four-card Ooze/Graveshifter/Altar/Plunderer review preserves the nontoken condition,
changeling, optional return-to-hand triggers, colored recast costs and separate token
and nontoken deaths. Independent source verification confirms Graveshifter costs 3B.
Sacrificing the original and one of its two copies yields four colorless mana and
two Treasures; spending three colorless and one Treasure to recast restores the
original while leaving resources and one copy. This is potentially unbounded under
the stated normal-resolution/no-replacement setup, not a two-card restriction or
proof of a win. Removing any piece or changing the reviewed text suppresses the
chain. Other notes preserve persist counters/duration, sorcery timing, tap costs,
once-per-turn draws, trigger multiplication, replacement effects and targeted land
removal. No general engine solver or exhaustive game-state proof is claimed.

### Prerequisites and presentation

The prior normalized cache omitted `notablePrerequisites` and initial card states.
New retrieval retains and validates these alongside physical quantities, templates,
mana, description and easy prerequisites. The process-local request cache version is
5. Existing persisted payloads remain readable as historical/partial evidence; missing
setup is explicitly unknown and blocks completeness, even if composition/age are fresh.
No composition fingerprint or saved owner answer is invalidated. Old caches are not
silently rewritten, and retrieval failures still preserve useful evidence.

The opt-in preview now leads with supported minimum/reasons, declaration conflicts,
freshness and explicit owner answers. Mechanical restrictions and answer conflicts
remain visible with disclosure sections closed. Bracket 2 is explicitly a computational
baseline, not a downgrade recommendation. Interaction chains, source-linked card
conditions, original outcome labels, quantities, mana, steps, setup, six dimensions,
coverage details and separate legality limitations remain accessible through native
`details` elements. Ordinary unsupported cards are not alarms or a manual questionnaire.
Owner-answer editing remains composition-checked and CSRF-protected. No global UI
switch or read-path network request was introduced.

### Legacy comparisons and discrepancy disposition

The DEV-010.4 report called the saved legacy blended value a displayed bracket.
Investigation showed the current bracket page actually displays the saved mechanical
minimum. Comparison JSON now explicitly separates saved blended estimate, saved
mechanics estimate, mechanical minimum/current display, owner declaration and v5
supported minimum. It identifies differences without clamping or overwriting any
saved value. The CLI accepts explicit `--assessment-provenance` (`unspecified`,
`reconstructed_development`, `synthetic`); it never infers historical production origin.
Strict local and explicitly scoped CI database endpoints and read-only transactions
remain unchanged.

Legacy combo-count messages now describe a deprecated density heuristic, not an
asserted primary win condition or incidental intent. Historical message text remains
in storage and in the raw `message` field; a separate `display_message` supplies safe
context on read. Future legacy estimates use the corrected wording. Legacy numeric
heuristics remain unchanged for backward compatibility: redesigning the deprecated
estimator is deferred, and its numeric result must not be used as a v5 restriction.

Every material DEV-010.4 discrepancy is addressed or bounded:
- Transport and multi-card heading defects corrected in DEV-010.4 are retained.
- Finite vocabulary, retained prerequisites, source-backed multi-card context,
  legacy intent wording, comparison terminology and disclosure hierarchy: corrected.
- Exhaustive interaction enumeration, all ordinary-card coverage and automatic proofs
  of arbitrary engines: deliberately deferred; not prerequisites for useful supported
  minimums or DEV-011 integration. Uncertainty remains visible.
- Existing caches without setup: readable but incomplete; subsequent successful
  retrieval can enrich them. No forced legacy rewrite during acceptance.
- Current owner declarations and unprovided intent answers remain unknown. No new
  material owner question arose; historical owner brackets are not current declarations.

### Six-deck acceptance rerun

The existing read-only comparison tooling was executed against the six explicitly
authorized development IDs with `reconstructed_development` provenance. All six
100-card composition fingerprints and both composition-scoped owner answers remain
valid. Read-only database transactions and before/after record digests confirm saved
legacy estimates/findings and intent rows were unchanged; declarations remain unset.
All six caches are still fresh, so no unnecessary external deck resubmission occurred.

All six supported minimums are unchanged. One finite-amplification finding moves from
unknown to reviewed finite; a known two-card candidate retains its owner-confirmed
incidental treatment. The complex-engine deck gains fourteen reviewed card contexts
and two complete multi-card chains without a two-card violation. Other decks gain
selected context where relevant. All six remain partial: this batch improves useful
coverage and explanation rather than relabeling unknown evidence as comprehensive.
Existing separate format checks remain without findings. Private before/after matrix,
discrepancy dispositions, source audit, owner-answer preservation and validation logs
remain outside Git; no full private decklist was added to tests or the corpus.

### Validation checkpoint

Implementation/test diff SHA-256 (`git diff --cached -- app scripts tests`,
excluding this ledger):
`e64bbe1b429299e873707074170178228e52da7ec9930bab67407d5da96afffb`.

- Ruff 0.15.15: actual whole-tree `.venv/bin/ruff check .` and
  `.venv/bin/ruff format --check .` exited 0; 377 Python files already formatted.
- Final targeted SQLite: 221 passed, 1 skipped, exit 0. PostgreSQL: 222 passed,
  exit 0, including strict endpoint/read-only comparison coverage.
- Final full SQLite: 2,381 passed, 5 skipped, exit 0 (77.88s).
- Final full PostgreSQL: 2,385 passed, 1 skipped, exit 0 (662.22s).
- Chromium/Firefox: 88 preview checks plus the existing browser suite and nine
  fixture tests; final rerun exited 0.
- Twenty-four pytest cases were added (23 classification/setup/legacy regressions
  and one missing-setup completeness case). Existing synthetic complete-evidence
  fixtures now explicitly retain their stipulated setup instead of assuming it.
- Six-deck read-only acceptance rerun passed; two independently downloaded public
  variants normalized with notable prerequisites/card states intact; all 19 feature
  records and 21 new card snapshots matched the downloaded source fields.
- Complete diff reviewed for classification, ownership, escaped rendering, preserved
  history/intent, bounded cache behavior, no read-path network and no scope expansion.
  `git diff --check` passed. Direct `.githooks/pre-commit` execution exited 0:
  staged pinned Ruff lint/format, pre-commit Ruff and deptry passed.

Exact regression commands use the existing untracked isolation wrapper; PostgreSQL
is only `cartarch_test` on `127.0.0.1:55432`, never the development or production DB:

```sh
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest tests/test_commander_v5_accuracy.py tests/test_commander_v5_completeness.py tests/test_commander_v5_reliability.py tests/test_commander_v5_retrieval.py tests/test_commander_v5_comparisons.py tests/test_bracket_floor.py tests/test_deck_bracket_page.py tests/test_combo_refresh.py tests/test_comparison_endpoint.py -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest tests/test_commander_v5_accuracy.py tests/test_commander_v5_completeness.py tests/test_commander_v5_reliability.py tests/test_commander_v5_retrieval.py tests/test_commander_v5_comparisons.py tests/test_bracket_floor.py tests/test_deck_bracket_page.py tests/test_combo_refresh.py tests/test_comparison_endpoint.py -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest tests/ -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest tests/ -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite npm run test:browser
PATH="$PWD/.venv/bin:$PATH" .githooks/pre-commit
```

Intermediate failures: one targeted invocation referenced a nonexistent test filename
(exit 4, no tests); corrected to the actual legacy test modules. The first stricter
completeness run failed two synthetic scenarios lacking setup metadata (exit 1 on
both backends); fixture setup was supplied, assertions retained, and final suites rerun.
No failing run is counted as a pass. The pre-existing nine-table schema drift is untouched.

Readiness: the subsystem is suitable for DEV-011 application-wide integration work
once the final validation/independent CI gates pass. Integration must preserve these
separate dimensions and explicit uncertainty; it must not turn the baseline into a
recommended declaration or promote legacy density heuristics to v5 restrictions.
This is not authorization to activate globally, deploy, or skip integration/rollback
acceptance and the later owner release decision.

## DEV-011 — application-wide integration and compatibility

Starting commit `fbd59991a1cd3c3acc43fd353f3c786f6fd9913e`, authorized feature branch.
Independently confirmed [CI #1243](https://github.com/jasonvandeventer/cartarch/actions/runs/49585332303)
completed successfully: PostgreSQL, SQLite and image/browser jobs all passed for that
exact commit. Clean preflight, complete AGENTS/ledger/synthetic and private acceptance
reports read, pinned Ruff 0.15.15 and executable `.githooks` verified.

The [consumer inventory, compatibility matrix and activation/rollback instructions](commander-v5-integration.md)
cover every identified bracket surface. Private list/detail/evaluation interfaces are
integrated; public shares and existing API/MCP export contracts intentionally retain
their bracket-free allowlists. Game history, ratings, matchmaking data and collection
analytics are not reinterpreted as v5 classifications. No schema or production changes.

### Activation, presentation and reliability

`COMMANDER_V5_ACTIVE` is explicit and false by default. Legacy/no-shadow, legacy/shadow
and active-v5 modes are supported. Active implies the local v5 evaluation worker even
if the optional legacy shadow flag is false. Invalid activation values fail startup.
Returning to legacy presentation does not modify records. Numeric owner declarations
remain unchanged. V5 tier names come from the reviewed dataset; the active evaluation
page does not display legacy VERIFIED claims or treat baseline 2 as downgrade advice.

The central private presentation contract supplies saved supported minimums, names,
known conflicts and evidence state. Lists add two batched owner-scoped queries, reuse
canonical membership/anchors already loaded, and never call the full shadow evaluator.
Detail badges use the same contract. Current composition, effective answers, Oracle
text/type and exact reviewed rule/evidence contents validate saved summaries. Missing
or obsolete summaries are pending/outdated until refreshed. Malformed matching-fingerprint
snapshots are repairable rather than skipped. Age-expired/missing combo evidence does
not conceal a still-current mechanical or owner-confirmed restriction. Compact summaries
remain partial; full assessment retains all six independent dimensions and separate
format-legality limitations. No request-path network call was introduced.

The owner explicitly authorized retaining the latest **100 v5 snapshots per deck**.
A new append serializes on the deck and prunes only older v5 snapshots in the same
transaction. Rollback restores insertion/pruning. Unchanged input does not append.
Legacy archives, legacy estimates, declarations and owner answers are not pruned.
No bulk history migration runs; pre-existing excess history is bounded on its next append.

The dated dataset remains authoritative independently of legacy uncategorized GC sync.
A reviewed future `legality_overrides` mapping replaces the prior unban fallback,
including explicit rebans or an empty mapping retiring the overlay. Legality remains
independent of bracket activation; the reviewed override cache keys the dated ruleset.
No official rule/category change or production data refresh was performed here.

### Development acceptance and performance

The six already-authorized development decks were evaluated through existing read-only
comparison tooling. All supported minimums, composition fingerprints, saved owner answers,
unknown intent, unset current declarations and separate cached-legality findings remain
unchanged. All six caches remain fresh and all six assessments partial. Legacy estimates,
findings and owner-intent records retain their DEV-010.5 digest. No redundant upstream
submission or production access occurred. New private v5 summaries were saved locally.

An isolated temporary loopback candidate server used the validated `cartarch_dev`
configuration, with startup daemons disabled for controlled rendering measurements;
the existing development application and its configuration were preserved. Worker mode
selection and refresh behavior were separately covered by regression tests. Chromium
and Firefox exercised all six evaluation pages plus the deck list at 390/1400px in
legacy, active-v5 and return-to-legacy modes: **84 page checks**, with additional badge
and evidence-note bounds checks. Visual inspection caught and corrected compressed
mobile evidence notes; new browser regressions pin the wrapping layout.

Timing uses ten warm HTTP samples per surface/mode after one warm-up. Final
measurements were repeated without concurrent regression suites:

| Surface | Original baseline | Candidate legacy | Active v5 | Return to legacy |
| --- | ---: | ---: | ---: | ---: |
| Six-deck list | 38.55 ms | 37.16 ms | 41.87 ms | 39.46 ms |
| Representative detail | 42.51 ms | 42.11 ms | 43.90 ms | 42.66 ms |
| Bracket page | 10.85 ms | 11.84 ms | 10.61 ms | 10.79 ms |

These are medians, not production load-test claims. Active list/detail incremental
cost versus candidate legacy was approximately 4.7 / 1.8 ms. The active list had a
107.18 ms maximum outlier; earlier contended runs were slower. All raw samples'
median/max summaries are private. The active list query-count regression remains
constant from one to thirteen non-variant decks. Existing shared-variant resolution
costs remain an explicitly retained scaling limitation.

### Validation checkpoint

Implementation/test staged diff SHA-256 (`git diff --cached --binary -- app tests`,
excluding documentation):
`cf2482faf0e967613cd062d3300c01278684c141d0148fce95ffc74edd55d659`.

- Ruff 0.15.15: actual whole-tree lint/format checks passed, exit 0; 379 files formatted.
- Targeted SQLite initial compatibility gate: 88 passed; final integration review:
  19 passed. Targeted PostgreSQL on the final Python implementation: 95 passed, exit 0.
- Full SQLite: 2,400 passed, 5 skipped, exit 0 (82.32s).
- Full PostgreSQL: 2,404 passed, 1 skipped, exit 0 (668.33s).
- Chromium/Firefox final suite: exit 0; **120 Commander checks**, 52 existing general
  assertions, ten Python fixture tests, plus game setup/art/token/ratings regressions.
- Nineteen new pytest cases cover modes, defaults, invalid configuration, current
  findings during incomplete evidence, owner isolation, API/public compatibility,
  rollback, retention/transaction rollback, malformed snapshot recovery, Oracle/rules/
  composition/answer invalidation, legality replacement and constant query count.
- Direct mandatory `.githooks/pre-commit`: exit 0; staged pinned Ruff lint/format,
  pre-commit Ruff and deptry passed. Hooks remained enabled; no bypass.
- Complete implementation/templates/CSS/tests/documentation diff reviewed for privacy,
  correct invalidation, atomic retention, compatibility, no request-network work,
  bounded writes and scope. `git diff --check` passed.

Commands use the existing isolated wrapper; PostgreSQL regression URLs are only
`cartarch_test` at `127.0.0.1:55432`. Local and explicitly authorized CI endpoint
regressions remain intact; no existing port-5432 service was contacted.

```sh
.venv/bin/ruff --version
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest tests/test_commander_v5_integration.py -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest tests/test_commander_v5_integration.py tests/test_commander_v5_shadow.py tests/test_commander_v5_preview.py tests/test_commander_v5_repository.py tests/test_commander_v5_refresh.py tests/test_deck_public_share.py tests/test_api_token.py tests/test_comparison_endpoint.py tests/test_gc_sync.py -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest tests/ -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest tests/ -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite npm run test:browser
PATH="$PWD/.venv/bin:$PATH" .githooks/pre-commit
```

Intermediate runs are not counted as final passes: a superseded PostgreSQL run was
interrupted during review (exit 1 from pytest teardown after SIGINT). A cross-user
test initially expected 404 for the detail page; existing behavior is a generic 200
missing-deck page, so the regression now pins that compatibility contract and absence
of private evidence. Temporary acceptance-server port reuse initially failed safely
without contacting another service; the verified empty listener was reused after
allowing closed-connection TIME_WAIT reuse. Mobile layout correction was validated
with final browser reruns. No known failing gate is waived.

Local validation is complete. Ready for DEV-012 installation/upgrade and actual-v4-binary
rollback rehearsal subject to the new independent CI gate. Presentation rollback is tested; binary/schema
rollback is not claimed. Selected interaction coverage remains partial, old caches
can lack setup metadata, and large shared-variant portfolios need separate performance
work. The nine-table baseline drift remains recorded separately and untouched. Global
activation, actual production comparisons, publishing, deployment and PR merge remain
outside this batch and require their separate authorization.

## DEV-012 — Upgrade and actual v4 binary rollback rehearsal (2026-12-15)

Starting commit `9150a99a13db53c02bb894711da63bf3b59da60c`; prerequisite CI #1244,
run `49603242994`, independently confirmed successful in all three jobs. Release tag
`v4.20.14` resolves to the required `9eaf19f2784aac4a999abbd4d937d8236d7febdf`.

The [sanitized rehearsal and proposed runbook](commander-v5-rollback-rehearsal.md)
records artifacts, exact build/driver commands, failures, operation matrix, logical
comparisons, revisions, timings, deployment triggers and cleanup. Private command logs,
synthetic backups/credentials and temporary artifacts remain outside Git. No private
acceptance decklists or production records were used.

### Completed work and engineering decisions

- Built the exact archived v4 source and initial/corrected candidate images locally.
  Actual application images, not flag emulation, exercised the rollback sequence.
  Three independent PostgreSQL 18 instances used new credentials, storage, run labels,
  an internal Docker network and loopback ports 55440–55442; the application used 18082
  with real HTTP probes on container loopback. Targets were verified before operations.
- Initialized with actual v4 migrations at `6b8e75cf3da3`; populated synthetic accounts,
  tracked/untracked decks, partners, shared cards, imports, declarations, legacy evidence
  and game history through supported application services/handlers. Restored a backup
  into a separate instance with exact logical equality of all 101 baseline rows.
- Upgraded to `f5c0c20261214`, preserving every baseline row and adding only the three
  Commander tables. Verified repeat upgrades, fresh installation, evaluation/intent/
  archive writes and latest-100 retention. Injected second-migration failure rolled
  back the first migration and revision; subsequent retry succeeded.
- Exercised eight actual runtime configurations across restored v4, candidate legacy/
  active, exact-v4 rollback, corrected-candidate return legacy/active and fresh legacy/
  active modes. Authentication, private pages, import/write, public/API compatibility,
  cross-user isolation, declarations and legacy refresh passed.
- Verified old-binary cache parsing, failed/successful mocked worker requests, game-linked
  retirement, hard deletion with populated v5 children, and byte-identical unrelated v5
  records during rollback. Return to v5 preserved legitimate writes and unchanged owner
  answers; changed composition/old cache fingerprints became stale and recovered.
- **Found pre-existing account-cleanup defects**, reproduced on original v4 schema:
  production `autoflush=False` left deck deletes pending before bulk location cleanup;
  normal lookup also omitted retired decks during hard account cleanup. Candidate now
  flushes within the same transaction and includes owned retired decks for hard cleanup.
  Five regression cases cover active/retired records, populated v5 tables, isolation,
  injected failure, rollback and retry. No changes to old immutable source or constraints.
- **Exact v4 remains restricted:** deleting an account with owned decks fails; retire-first
  is not a workaround. Reversible deactivation and empty-account deletion passed. Do not
  claim unrestricted binary rollback. The new candidate's account cleanup passed for
  both active and retired deck fixtures.
- **Old PreSync fails** on the expanded revision (exit 255); a compatible candidate
  migrator succeeds. The runbook requires separately pinned application/migrator digests,
  not an old `upgrade head`, downgrade or restamp. Local GitOps review also found unbounded
  major semver selection and automated reconciliation. No live configuration was queried
  or changed; safeguards remain proposed production prerequisites.
- Same 16 schema-drift operations across the previously documented nine tables on
  baseline, upgraded, fresh and final schemas; no new Commander drift or unrelated repairs.

### Validation checkpoint

Python implementation/test staged-diff SHA-256 (relative to starting HEAD, `git diff
--cached --binary -- app tests`):
`4fd0b085c1ec300386858e2e70a973112dec7da939ff493abfe34d81debb036a`.
Corrected image application-only patch SHA-256:
`40c6d999ea3e15bd663b1a5dd9a533076fe16df8e94ba211a91fa8e7681f22a8`.
Documentation is outside these diff identities; the mandatory hook validates the
complete final staged tree as well.

- Actual Ruff **0.15.15**, whole-tree `check .` and `format --check .`: exit 0;
  380 Python files formatted.
- Targeted SQLite account/FK tests: **20 passed**, exit 0, 1.08s.
- Targeted PostgreSQL account/FK/integration tests: **39 passed**, exit 0, 15.26s.
- Full SQLite: **2,405 passed, 5 skipped**, exit 0, 81.57s.
- Full PostgreSQL: **2,409 passed, 1 skipped**, exit 0, 664.00s.
- Chromium/Firefox: exit 0, **120 Commander checks**, 52 existing general assertions,
  ten fixture tests, plus art/token/game/ratings browser regressions. No templates or
  JavaScript changed; this additional run preserved the presentation compatibility gate.
- Migration/actual-binary rehearsal: completed with the explicit unsupported old-account
  operation and failed old migrator recorded above; final corrected candidate, fresh
  installation, data integrity and migration rollback/retry assertions passed.
- Complete diff reviewed for ownership, atomic deletion, retired-deck handling, privacy,
  migration compatibility and scope; `git diff --check` passed. Direct mandatory hook
  exited 0: staged-tree pinned Ruff lint/format, pre-commit Ruff and deptry passed.
  The ordinary commit uses the same enabled hook again; no bypass.

```sh
.venv/bin/ruff --version
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest tests/test_account_delete_production_session.py tests/test_fk_parent_delete.py -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest tests/test_account_delete_production_session.py tests/test_fk_parent_delete.py tests/test_commander_v5_integration.py -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest tests/ -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest tests/ -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite npm run test:browser
PATH="$PWD/.venv/bin:$PATH" .githooks/pre-commit
```

Normal PostgreSQL regression commands were guarded to `cartarch_test` at
`127.0.0.1:55432`. Existing local/explicit-CI endpoint safety tests remain unchanged.
No existing 5432 service was contacted. Rehearsal databases used only their independently
verified containers, with internal 5432 endpoints on the isolated run-specific network.

Cleanup confirmed no run-labelled containers, volumes or network remain. Local images
and private artifacts are retained outside Git for review, with private-directory access.
An initial permission-hardening pass encountered container-owned files; cleanup was
retried successfully after restricting chmod to owner-owned files. The parent directory
is private. No development or regression infrastructure was removed.

### DEV-013 readiness

Ready to carry this evidence and the corrected candidate into **DEV-013 release
acceptance**, subject to independent CI and resolution/explicit acceptance of the
rollback restrictions. Not ready to claim unrestricted v4 rollback or authorize a
production release. Required production-side work: immutable independently selected
migration/application images, prevention of premature major-version promotion, verified
backup/restore and post-backup-write handling, and an accepted account-deletion policy
or separately rehearsed corrected rollback release. All remain proposals; no global
activation, production operation, merge, image publication or release tag occurred.

## DEV-013 — Final release acceptance and operational safeguards (2026-12-15)

Starting commit `b3aa7267afb5a5014764bb878abec7cc4982f93a`. Independently confirmed
CI #1245/run `49639085376`: all three jobs succeeded. The complete owner-supplied
DEV-013 specification governs this batch. No publication, tag, merge, deployment,
production access or global activation was authorized or performed.

### Release proposal and safeguards

The [release proposal/runbook](release/v5.0.0/README.md) includes the final compatibility
matrix, blocker/limitation dispositions, draft v5.0.0/v4.20.15 Chronicle records,
application/migrator/scheduled image pinning, proposed GitOps patch, go/no-go checklist,
staged rollout, rollback/disaster recovery and post-deployment verification.

- Offline tooling reads exact non-secret GitOps blobs at
  `cd9afab0e271a7ae2962ada891105816ec66073c`, independently assigns immutable image
  references, renders with actual Kustomize 5.8.1, and validates image roles, PreSync,
  disabled flags and suspended scheduled writes. It never deploys or accesses secrets.
- Initial and rollback render fixtures passed. Changing application image retains the
  compatible v5 migrator and scheduled image. The proposal patch applies to the reviewed
  source; source checkout and deployment-tracked branches remained untouched. Render-only
  secret stub and synthetic digest fixtures stay outside Git. Committed templates use
  deliberately invalid required-value placeholders until reviewed final artifacts exist.
- Proposed updater uses an explicit major constraint and non-deployed candidate branch.
  Automatic patch/minor discovery remains; unattended deployment is **not** claimed safe
  without a digest/schema compatibility promotion gate. Owner must accept reviewed
  promotion or separately authorize that gate. Major promotion remains explicit.
- Publication policy stays at approved major **4**, rejecting a v5 tag or non-tag manual
  dispatch before registry credentials/push. Publishing references a protected-environment
  declaration; configuring/verifying actual required reviewers and bypass restrictions
  remains an explicit owner prerequisite, not an assumed live safeguard.
- PyYAML 6.0.5 is explicitly declared for the manifest tool; it was already present as a
  transitive dependency of uvicorn[standard] in the initial local image. No evaluator,
  application route/template, public/API contract or production configuration changed.

### Corrected actual-v4 acceptance

Exact baseline `9eaf19f2784aac4a999abbd4d937d8236d7febdf`, plus only the two DEV-012
account-cleanup fixes. Isolated local backport commit:
`897933151d0bb227ed799f4164646b4f575d7fa6`, branch `rehearsal/dev013-v4.20.15`, push
disabled. The complete old tree passed actual pinned Ruff and the same mandatory
staged-tree Git hook before this local commit. No v5 source or unrelated code backported.

Provisional v4.20.15 image:
`sha256:3ce2ea8200fc3e099801636dc858d248396cf957552345e30f30671122fb1442`.
Final local v5 proposal image:
`sha256:52a721544b03628210ae5df1fdfd5f880824b5ed1683ca53a0bda0b6eb7807e3`.
Exact base/patch/file identities and other baseline images are in the proposal. APP_VERSION
values are provisional; runtime Chronicle still reports 4.20.14 until reviewed drafts are
promoted. These are rehearsal artifacts, not publishable final release-record artifacts.
That distinction and the required final rebuild/verification are explicit release gates.

New isolated PostgreSQL instances on loopback 55450–55452, an internal run-labelled
network, separate credentials/volumes and app port 18083 were verified before operations.
Actual v4-chain baseline, backup/restore, v5 upgrade and repeated migration preserved
logical data. Old migrator still fails safely at the unknown revision; independently
retained compatible migrator succeeds. Fresh schema and final schema retain the same
nine-table drift baseline, without constraint changes.

Ten real-container HTTP mode checks passed across corrected v4, v5 legacy/active,
return and fresh installation. Eight dedicated account cases passed: active/retired ×
success/injected failure with retry × original/expanded schema. Expanded cases populated
all three v5 tables. Cascades, transaction rollback, game-history guards and unrelated
records are preserved. Legitimate rollback imports/edits survived return; stale caches
and changed-composition answers invalidated/recovered while unchanged answers survived.

The old full PostgreSQL suite initially encountered leftover v5-only test fixture tables
in `cartarch_test`. The failed run was stopped (exit 130); first failure reproduced;
only those test fixtures were reset on the guarded regression endpoint, then the full
old suite passed. No expanded rehearsal tables were dropped. Two account-harness attempts
failed on a case-sensitive lookup after supported username normalization; corrected lookup
and explicit inventory fixtures passed the final matrix. Neither issue is counted as a pass.

### Final acceptance record

Fresh official-source comparison confirmed all 59 categorized Game Changers exactly.
Retained audited 1,360-feature snapshot hash and all 19 reviewed outcomes/21 added Oracle
records matched. Dated ban/legality separation and all earlier bounded-coverage limitations
remain. No new interaction classification or exhaustive-solver claim was introduced.

The six previously authorized development decks passed a new database-enforced read-only
comparison: composition fingerprints, declarations and applicable owner answers unchanged;
no new external deck submission or production data. All remain partial assessments.
Private reports/logs/backups remain under `/tmp/cartarch-dev013/`, outside Git.

### Validation checkpoint

Proposed code/config/test diff SHA-256 (`git diff --cached --binary -- .github
requirements.txt scripts tests`, relative to starting HEAD):
`4fcb422acb3153ee4195b950af1dd1031bd84ad7cb5f40776edac719d845c120`.
Documentation/normalized patch context is outside this identity. Final-image runtime overlay
manifest hash: `1f9775373d39a96e99dba09f3df30110ebae2b7c3a60dce5bd751343a7283bb3`.

- Ruff **0.15.15**: complete v5 tree lint/format exit 0, 384 files; complete corrected v4
  tree lint/format exit 0, 347 files. No bypass or inferred pass.
- Targeted v5 publication/proposal/existing deployment-gate tests: **51 passed**, exit 0.
  Proposal/comparison endpoint/synthetic group: **69 passed**, exit 0. Final targeted
  PostgreSQL policy/proposal/account-cleanup/endpoint tests: **58 passed**, exit 0, 2.60s.
- Full corrected-v4 SQLite: **2,146 passed, 4 skipped**, exit 0, 85.42s.
- Full corrected-v4 PostgreSQL: **2,149 passed, 1 skipped**, exit 0, 585.60s.
- Full v5 SQLite: **2,441 passed, 5 skipped**, exit 0, 75.63s.
- Full v5 PostgreSQL: **2,445 passed, 1 skipped**, exit 0, 698.16s.
- Chromium/Firefox: exit 0; **120 Commander checks**, 52 general assertions, ten fixture
  tests and existing art/token/game/ratings regressions.
- Thirty-six new pytest cases cover release policy, immutable roles, activation, major
  selection, old migrator rejection, candidate branch isolation and extra-image tampering.
- Actual binary matrix, six-deck read-only check, official category comparison, retained
  evidence integrity, Kustomize renders and exact-source patch applicability: exit 0.
- Compatible upgrade 0.908s, baseline migration 1.484s, backup/restore 0.107s/0.645s,
  clean installation 1.289s; final image build 27.764s; corrected-v4 provisional build
  19.290s. These small synthetic timings include process overhead, not production capacity.
- Mandatory direct staged-tree hook passed (Ruff lint/format and deptry), exit 0; ordinary
  final commit uses the same enabled hook. Full diff review covers scope, immutable role
  separation, privacy, workflow dependency order, placeholders and non-production boundaries.

```sh
.venv/bin/ruff --version
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest tests/test_release_policy.py tests/test_release_proposal.py tests/test_verify_deploy_version_gate.py -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest tests/test_release_proposal.py tests/test_comparison_endpoint.py tests/test_commander_v5_comparisons.py -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest tests/test_release_policy.py tests/test_release_proposal.py tests/test_account_delete_production_session.py tests/test_comparison_endpoint.py -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest tests/ -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py postgres .venv/bin/pytest tests/ -q --tb=short
.venv/bin/python /tmp/cartarch-v5-validate.py sqlite npm run test:browser
.venv/bin/python /tmp/cartarch-dev013/run_six_decks.py
.venv/bin/python scripts/prepare_commander_release.py --gitops /home/jason/lab/vanfreckle-platform --lock /tmp/cartarch-dev013/render-only-lock.json --output /tmp/cartarch-dev013/render-initial
.venv/bin/python scripts/prepare_commander_release.py --gitops /home/jason/lab/vanfreckle-platform --lock /tmp/cartarch-dev013/render-only-rollback.json --output /tmp/cartarch-dev013/render-rollback
PATH="$PWD/.venv/bin:$PATH" .githooks/pre-commit
```

Corrected-v4 full suites ran from the isolated checkout using the same endpoint-guarding
wrapper and absolute venv Python/pytest paths. Normal PostgreSQL tests remained exclusively
on `cartarch_test` at 127.0.0.1:55432; no existing 5432 service was contacted. Existing local
and explicitly authorized CI endpoint tests remain unchanged.

Cleanup verified no DEV-013-labelled containers, volumes or internal network remain.
Local images, isolated backport checkout and private evidence are retained outside Git.
Ordinary development/regression infrastructure and GitOps source were not removed or changed.
Release recommendation: **ready for explicit owner review of the concrete proposal**, with
operational approval/setup decisions enumerated in its blocker table. Not production approval,
not a claim that live safeguards exist, and not authorization for global activation.

## Release scope reduction — final local preparation (2026-12-16)

The owner narrowed the remaining work to shipping v5 safely. No additional
infrastructure hardening, feature development or repeated baseline rollout is on
the critical path. The consolidated procedure is
`docs/release/v5.0.0/FINAL-RELEASE-PROCEDURE.md`.

PR #186's feature branch incorporates current main
`bc5482a5f1890399c7ac90c1fe1904fe3aa950fd` without dropping the installed publication
permissions/environment gate or the v5 PostgreSQL comparison CI marker. V5 version
records now say 5.0.0, preparation date 2026-12-16; production main stays at major 4 until
explicit owner authorization. The final draft PR proposes major 5 and tests that
other majors remain rejected, avoiding another policy-only release checkpoint. The existing release helper now preserves the actual
`main:cartarch-image-candidates` routing and targets current GitOps `b786331...`.
The refreshed exact current-artifact pin patch is retained, but its application is
combined with the eventual v5 digest promotion rather than deployed separately.

The failed recovery drill's embedded timeline-1 manifest is not evidence of
corruption in the selected timeline-6 backup. A synthetic reproduction using actual
Barman 3.18.0 copy/filter functions proves that an existing manifest is copied
unchanged; treating it as the current backup's authoritative manifest was a
provenance/validation defect. The exact historical origin and physical backup's
recoverability remain unproved. Cleanup/revocation are complete. A separately
authorized logical production dump and isolated restore is the recommended short
path to a demonstrably usable recovery point; no new production backup was taken.

Corrected-v4 source is prepared at local commit
`8dbbb4b7fba6b07bde5ba369bffef9c3d22a7897` in
`/tmp/cartarch-release-final/rollback`, with remote push disabled. The account-fix
diff from v4.20.14 is byte-identical to DEV-013 (SHA256
`7b627ea1d1035ca48cf25221d6321d0eab7c5e0e19eff9d2f4db83f08b030b96`). Only final
version records and the existing protected-publication backport were added to
that rehearsed candidate. No expanded-schema rollback matrix was needlessly
repeated. This artifact is intended for publication without a preliminary rollout.

Validation of the reconciled tree:

- Ruff 0.15.15 full-tree lint/format passed; corrected-v4 full-tree checks also passed.
- V5 SQLite: 2,441 passed, 5 skipped, 82.07 s; PostgreSQL: 2,445 passed, 1 skipped,
  663.50 s; all exits zero. Browser regression command passed for both engines.
- Corrected-v4 SQLite: 2,158 passed, 4 skipped, 74.81 s; protected publication and
  version metadata are included. Prior DEV-013 PostgreSQL/actual-binary rollback
  evidence applies to the unchanged two-file application fix.
- Targeted publication/proposal tests: 36 passed, exit zero.
- Full five-resource production render matches the prior independent-pin render.
  Final-release render differs only in three image references, two explicit false
  flags and CronJob suspension. Secret and Service are identical. Synthetic
  digests are confined to local render fixtures; committed proposal placeholders
  remain deliberately invalid until real publication identities exist.
- `no-archiver` ran successfully from the GitOps checkout. An initial invocation
  from Cartarch's directory was a no-op and was not counted as validation.
- Two initial SQLite attempts stalled under sandbox socket restrictions and were
  stopped, then rerun successfully outside that boundary using the same isolated
  test-data guard. They are not counted as passes.

Detailed sanitized command logs, synthetic source reproduction and artifact records
are outside Git in `/tmp/cartarch-release-final`. Required remote CI must run on the
new exact PR head; earlier successful CI is not reused as evidence for this tree.
No main merge, publication, tag creation, production write/migration/deployment,
backup-policy change or v5 activation is authorized by this checkpoint.
