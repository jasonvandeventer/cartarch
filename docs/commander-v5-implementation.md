# Commander bracket modernization — v5.0.0

Baseline: v4.20.14, 9eaf19f2784aac4a999abbd4d937d8236d7febdf.
Branch: feat/commander-brackets-v5.
Production publication requires explicit owner approval. No production tags or merges during isolated preparation.

## Ledger
- [x] Static audit of bracket service, schema, deck routes, refresh daemon, GC sync and GitOps configuration.
- [x] Inactive December 14 reference dataset committed.
- [x] Verify dataset tests and existing regression suite through PR CI (49341237267).
- [x] Validate additive snapshot schema and repository through CI (49352867486).
- [ ] Implement pure evaluator, canonical resolved decklist, intent evidence and independent freshness/retry.
- [ ] Integrate UI, legality refresh, cleanup and public/API compatibility.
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
