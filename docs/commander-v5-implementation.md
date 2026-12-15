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
- [ ] Expand interaction coverage beyond the explicitly supported subset.
- [ ] Integrate active UI/public/API surfaces and refresh/supersede the dated legality overlay.
- [ ] Rehearse fresh installation, upgrade and v4 rollback on expanded schema.
- [ ] Shadow comparison and development acceptance.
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
