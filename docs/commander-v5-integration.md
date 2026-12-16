# DEV-011 consumer and compatibility inventory

The activation switch selects private presentation, not owner declarations or historical
results. The dated reviewed rules remain independent of the legacy SQL Game Changer
list. No production configuration is changed by this integration.

## Operating modes and rollback

| COMMANDER_V5_ACTIVE | COMMANDER_V5_SHADOW | Interface | Evaluation service |
| --- | --- | --- | --- |
| absent / false | absent / false | Existing legacy | Existing combo/legacy worker only |
| false | true | Legacy plus opt-in preview | Also local v5 snapshot worker |
| true | false or true | V5 private interfaces | Local v5 snapshot worker always enabled |

`COMMANDER_V5_ACTIVE` accepts only `true` or `false` (case-insensitive, whitespace
trimmed). Invalid values fail startup before startup side effects. Active mode
implies the required shadow worker; explicitly disabling the optional shadow preview
cannot disable that dependency. There is no configuration that selects active v5
while suppressing its worker. Both switches are process configuration: restart after
changing them. The existing combo evidence worker remains enabled in all modes.

For an isolated acceptance instance, set `COMMANDER_V5_ACTIVE=true` and restart that
instance. Inspect pending/outdated summaries and allow a worker traversal, or use
**Save current local assessment** on an owner's evaluation page. This POST evaluates
only local evidence; it never fetches Spellbook. Confirm known conflicts, evidence
age and separate legality findings. Active lists/details read saved summaries and
may temporarily show pending after activation until a successful evaluation.

For presentation rollback, set `COMMANDER_V5_ACTIVE=false` and restart. Set
`COMMANDER_V5_SHADOW=true` to retain the preview/worker, or false to disable both.
No rollback operation deletes snapshots, intent, declarations, legacy estimates or
archives. Numeric declarations are never converted between rule versions. This is
presentation rollback. The [DEV-012 actual-binary rehearsal](commander-v5-rollback-rehearsal.md)
records the separate v4 migration-job and account-deletion restrictions.

## Audited consumers

Inventory based on repository-wide searches for bracket, Game Changer, declaration,
legacy estimate, tier names and list readers, followed by route/service/template review.

| Surface / implementation | Previous behavior | Active v5 behavior | Compatibility / disposition |
| --- | --- | --- | --- |
| Private `/decks`, `list_decks`, featured/list cards in `decks.html` | Saved legacy mechanical floor beside numeric declaration | Shared v5 badge, named supported minimum, conflict, evidence state, explicit baseline caveat | Existing numeric legacy annotations unchanged; new private presentation attribute; two batched summary queries |
| Private deck detail, `deck_detail.html` | Saved legacy hero badge; dormant old v2 panel | Same central v5 badge contract as list | Dormant v2 panel remains dormant; no changes to measured strength, game history or consistency |
| `/decks/{id}/bracket` | Legacy declaration/floor plus optional shadow preview | V5 assessment hierarchy, six dimensions, named declaration choices; legacy VERIFIED panel hidden | Legacy interface preserved when off; GET has existing single-deck local preparation, no writes/network |
| Declaration POST | Owner numeric 1–5, or NULL | Identical persistence; version-aware selector labels | No inferred or rewritten declarations; declarations below restrictions still allowed and explained |
| Preview intent POST | Composition-checked, owner-scoped, CSRF-protected | Same endpoint and protections, available whenever active | Unknown remains unknown; contradictory answers cannot override mechanics |
| Refresh POST | Save local legacy estimate | Save local v5 assessment | Legacy estimates/history untouched in active POST; errors roll back |
| Deck creation/editing/commander role/partner/shared membership | Existing canonical composition and numeric declaration model | Unchanged authoring; affected summaries invalidated on read | No implicit answer/declaration conversion; import quantities/printing semantics preserved |
| Imports and exports, text/JSON | Existing deck content contracts | Identical | No private evidence/answers added to exported contents; explicitly retained for compatibility |
| Public token share `/d/{token}`, public projection, `deck_public.html` | Allowlisted contents; excludes brackets, intent, notes, account data | Identical allowlist; no v5 summary | Intentional privacy boundary, not an integration omission; token revocation unchanged |
| `/api/v1/decks`, `/api/v1/decks/{id}` and MCP consumers of these exports | Basic list and existing content export; no bracket contract | Byte-equivalent JSON semantics | No new v5 fields; versioned authenticated API can be separate future work if requested |
| API collection/value/me | Owner-scoped collection/account contracts, no bracket fields | Unchanged | Existing authentication and privacy boundary retained |
| Game setup/matchmaking deck picker, playgroups, filters | Basic deck identity/commander and measured gameplay data; no bracket consumer | Unchanged | Do not substitute v5 restriction minima for ratings or historical strength |
| Dashboard and collection summaries | Collection value/counts and gameplay rollups; no bracket consumer | Unchanged | No added per-deck assessment work |
| Administration/account deletion/deck retirement | Existing cascade cleanup and legacy archive | Same cleanup; summaries owner-scoped and exclude retired decks | No new admin exposure or schema migration |
| Background combo/legacy recovery | Existing bounded network retrieval and independent legacy recovery | Unchanged; v5 worker also runs when active | Required legacy compatibility records remain available on rollback |
| V5 refresh worker and repository | Changed-fingerprint append-only snapshots | Same evaluation; snapshots carry private summary metadata; latest 100 per deck | Owner-authorized retention; atomic per-deck pruning, no changes to legacy archive/intent |
| Game Changer synchronization (`jobs/gc_sync.py`) | Report/apply uncategorized upstream names to legacy SQL tables | Still legacy only; never writes v5 JSON or categories | V5 corpus cannot be silently replaced by this job; legacy refresh semantics preserved |
| Format legality (`brackets/legality.py`, deck legality) | Dated Commander unban overlay over cached format metadata | Independent of presentation; reviewed replacement supported | No bracket minimum grants legality; other formats unchanged |
| `_deck_panels.html`, dormant detail estimate fragment | Former bracket panel disabled | Still disabled | Kept for legacy compatibility, not activated or redesigned |
| CSS, JavaScript, labels/help | Numeric bracket styling; no JS classification | Shared macro uses existing numeric styling; server-side names from reviewed rules | No client-side classifier; browser tests cover disclosure, desktop/mobile and rollback labels |
| Local comparison CLI / synthetic tooling | Read-only legacy/v5 comparison with strict local/CI endpoints | Unchanged contract | No production imports or broad endpoint exception |

## Presentation and evidence contract

`app/brackets/presentation.py` owns mode selection, tier options and private summary
presentation. It never classifies cards or calls the network. The evaluator and
shadow adapter remain the classification authorities. Templates do not calculate
v5 conflicts: those require a positive restriction finding, not baseline 2.

Snapshot summaries are versioned by exact composition, effective owner answers,
engine, current card Oracle text/type and reviewed rules/evidence contents. New composition, changed answers,
old incompatible payloads, updated Oracle text or changed reviewed data produce pending/outdated states;
an older minimum is not presented as current. Commander anchors, quantities, partners
and shared cards use the existing canonical resolver. Saved numeric declarations
can change without rerunning classification; conflicts are derived from saved findings.

Freshness is checked from the current cache on list/detail reads. Age expiry or
missing evidence does not hide a still-valid mechanical or owner-confirmed minimum.
Compact summaries always say partial: a fresh cache alone does not certify complete
prerequisites or interaction coverage. The full assessment page retains all six
independent dimensions, setup limitations, source-backed interactions and owner answers.
Ordinary unsupported cards remain optional details, not a questionnaire. Format legality
continues to be shown by the separate deck legality surface.

Lists reuse already-loaded resolved membership and commander anchors, and add exactly
two owner-scoped queries for snapshots/intent regardless of non-variant deck count.
They do not run the full shadow evaluator. The existing variant-share resolution query
cost is retained (not introduced by v5); large shared-variant portfolios remain a
separate optimization opportunity. Detail summaries use the same contract. No read
path writes snapshots or makes an upstream request.

## Retention

The owner explicitly approved keeping the latest 100 v5 snapshots per deck during
DEV-011. A new append locks the deck, inserts and prunes older v5 rows within the
caller's transaction. Rollback restores both insertion and pruning. Unchanged inputs
do not append. Existing histories over the limit are pruned on their next changed
append, not by a broad migration. Legacy archives, current legacy records, declarations
and composition-scoped answers are untouched. Disabling v5 does not trigger pruning.

## Reviewed rules and legality lifecycle

The current `RULESET_ID` selects the committed dated JSON dataset. A future official
update requires independent source review, a new dated file with all categories and
thresholds, an explicit selector/version change, evaluator review where rule semantics
change, and regressions for additions/removals/category changes. Merely downloading
uncategorized Scryfall names never activates v5 rules. Keep previous dated files for
historical interpretation. Summary rule/evidence hashes invalidate older results even
when a maintainer changes content without changing a display version.

Legality is independent of activation. A future reviewed dataset may supply
`legality_overrides` mapping exact names to `legal`, `banned`, `restricted` or
`not_legal`. This mapping **replaces** the legacy dated `unbanned` fallback; an empty
mapping retires the overlay and delegates to refreshed cached format legality. A
future reban can therefore supersede an earlier unban without editing cached card
records. Review the complete desired overlay, official effective date and source,
refresh upstream legality metadata before retiring it, and restart the application.
Do not retain old unbans automatically in a newer ruleset. No official update or
production synchronization is performed by this batch.

## Acceptance and release boundary

Validation results, six-deck private acceptance, timing measurements and limitations
are recorded in the implementation ledger. Private exports/reports remain outside Git.
Nine-table pre-existing schema drift remains unrelated and untouched. DEV-012 rehearsed
installation/upgrade and the actual v4 binary on the expanded schema; its documented
migration-job and account-deletion restrictions preclude unrestricted binary rollback.
Independent CI and owner release approval remain prerequisites for production activation.
