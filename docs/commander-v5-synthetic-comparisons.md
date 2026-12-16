# DEV-010.3 synthetic shadow comparisons

These are synthetic restriction probes, not imported decks or claims of format legality. Each tracked fixture has 100 cards (a synthetic vanilla commander and Plains fill), except the explicit incomplete case. Partner/share cases use target anchors and inbound shared membership. Duplicate basics and synthetic names intentionally isolate mechanics; format legality is not tested.

Expected v5 outcomes were written explicitly before executing the comparison, from the official December 14 restrictions: zero Game Changers gives calculation baseline 2; 1–3 gives 3, 4–6 gives 4, 7+ gives 5; permanent fast mana requires 4 (four such cards require 5); intended two-card combos and repeated extra turns require 4; confirmed mass land denial requires 5. Finite/incidental and multi-card interactions do not automatically establish prohibited intent. Untracked decks have no minimum. Exhibition suitability is subjective and baseline 2 alone cannot establish a conflict.

Source: [official bracket update](https://magic.wizards.com/en/news/announcements/commander-brackets-beta-update-december-14-2026). The expected values are constants in `tests/fixtures/commander-v5-synthetic.json`; they are not calculated using the evaluator under test.

The historical comparison fixture uses one active legacy Game Changer (Aura Shards) and the existing legacy evaluator. Legacy numbers below are observed comparison inputs, not an independent claim about current official rules. Owner answers are composition-scoped v5 answers.

| Scenario | Legacy minimum | Expected v5 | Observed v5 | GC added/removed | Mechanical findings | Combo groups | Intent conflicts | Evidence / coverage | Declaration |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exhibition | 2 | 2 | 2 | 0/0 | none | none | none | fresh / bounded reviewed coverage | no known conflict |
| low-power | 2 | 2 | 2 | 0/0 | none | none | none | fresh / bounded reviewed coverage | no known conflict |
| game-changers-1 | 3 | 3 | 3 | 0/0 | game_changers | none | none | fresh / partial | no known conflict |
| game-changers-2 | 3 | 3 | 3 | 1/0 | game_changers | none | none | fresh / partial | no known conflict |
| game-changers-3 | 3 | 3 | 3 | 2/0 | game_changers | none | none | fresh / partial | no known conflict |
| game-changers-4 | 3 | 4 | 4 | 3/0 | game_changers | none | none | fresh / partial | no known conflict |
| game-changers-5 | 3 | 4 | 4 | 4/0 | game_changers | none | none | fresh / partial | no known conflict |
| game-changers-6 | 3 | 4 | 4 | 5/0 | game_changers | none | none | fresh / partial | no known conflict |
| game-changers-7 | 3 | 5 | 5 | 6/0 | game_changers | none | none | fresh / partial | no known conflict |
| fast-mana-one | 2 | 4 | 4 | 1/0 | game_changers, permanent_fast_mana | none | none | fresh / partial | no known conflict |
| fast-mana-four | 2 | 5 | 5 | 4/0 | game_changers, permanent_fast_mana | none | none | fresh / partial | no known conflict |
| intentional-infinite | 4 | 4 | 4 | 0/0 | none | infinite | none | fresh / bounded reviewed coverage | no known conflict |
| incidental-infinite | 4 | 2 | 2 | 0/0 | none | infinite | none | fresh / bounded reviewed coverage | no known conflict |
| finite-interaction | 4 | 2 | 2 | 0/0 | none | finite | none | fresh / partial | no known conflict |
| unknown-interaction | 4 | 2 | 2 | 0/0 | none | unknown | none | fresh / partial | no known conflict |
| three-card-engine | 2 | 2 | 2 | 0/0 | none | multi_card | none | fresh / partial | no known conflict |
| conditional-turn | 2 | 2 | 2 | 0/0 | none | none | none | fresh / bounded reviewed coverage | no known conflict |
| turn-recursion | 2 | 2 | 2 | 0/0 | none | none | none | fresh / partial | no known conflict |
| repeated-turns | 2 | 4 | 4 | 0/0 | multiple_extra_turn_effects | none | extra_turn_answer_conflict | fresh / bounded reviewed coverage | known conflict |
| land-denial | 2 | 5 | 5 | 0/0 | mass_land_denial | none | land_denial_answer_conflict | fresh / bounded reviewed coverage | known conflict |
| evidence-missing | 2 | 5 | 5 | 0/0 | mass_land_denial | none | land_denial_answer_conflict | missing / bounded reviewed coverage | known conflict |
| evidence-malformed | 2 | 5 | 5 | 0/0 | mass_land_denial | none | land_denial_answer_conflict | malformed / bounded reviewed coverage | known conflict |
| evidence-stale | 2 | 5 | 5 | 0/0 | mass_land_denial | none | land_denial_answer_conflict | stale / bounded reviewed coverage | known conflict |
| evidence-expired | 2 | 5 | 5 | 0/0 | mass_land_denial | none | land_denial_answer_conflict | expired / bounded reviewed coverage | known conflict |
| partner-shared | 2 | 5 | 5 | 0/0 | mass_land_denial | none | land_denial_answer_conflict | fresh / bounded reviewed coverage | known conflict |
| untracked | 2 | None | None | 0/0 | none | none | none | missing / unavailable | unknown |
| incomplete | 2 | 5 | 5 | 0/0 | mass_land_denial | none | land_denial_answer_conflict | fresh / bounded reviewed coverage | known conflict |
| owner-intent-unknown | 2 | 2 | 2 | 0/0 | none | none | none | fresh / bounded reviewed coverage | no known conflict |

All 28 expected minimum, completeness and declaration-conflict assertions passed. No comparison persisted a v5 evaluation. All six dimensions remained present; format legality remained separate. Known mechanical findings and declaration conflicts survived missing, malformed, composition-stale and expired evidence. Ordinary unsupported cards need no manual per-card classification.

Discrepancies found and corrected: three-card engines previously disappeared from coverage limitations, and an Exhibition declaration could be flagged solely because the calculation baseline is 2. Multi-card engines now remain explicit contextual evidence; conflicts require a supporting restriction finding. Reviewed individual effects still do not prove arbitrary cross-card interactions.

Reproduce in the isolated test environment:

```sh
COMMANDER_SYNTHETIC_REPORT=/tmp/commander-synthetic.jsonl .venv/bin/python /tmp/cartarch-v5-validate.py sqlite .venv/bin/pytest -q tests/test_commander_v5_comparisons.py
```

The optional JSONL report includes the previous assessment, new minimum, GC names/differences, mechanical findings, combo groups, intent conflicts, limitations, six dimensions and explanations. It contains synthetic data only. Use a new output filename for each run.

## Procedure for the six owner decks (future authorized work)

1. Obtain six owner-supplied text exports and explicit authorization to import them locally. Do not retrieve production records, credentials, backups or decklists. Keep private exports and generated reports outside Git.
2. Verify the isolated app is bound to `127.0.0.1:18080` and its database is `cartarch_dev` on `127.0.0.1:55432`, without displaying credentials. Use a dedicated development owner/account. Do not repoint the test wrapper at this database: the test suite recreates its schema.
3. Import the supplied text using the development application. Record only the six new development deck IDs. Confirm commander/partner anchors, quantities, missing printings, shared variants, pending rows and tracked state against each supplied export before requesting evidence.
4. Review declarations and owner intent with the owner. Record unknowns as unknown. Keep v5 opt-in; do not alter active application-wide behavior. Any external Spellbook retrieval sends card composition, so obtain authorization for that disclosure when authorizing this import/comparison batch.
5. Preserve a legacy assessment, then run the comparison CLI for those six explicit IDs and that owner ID. Source DATABASE_URL privately from local development configuration; keep the strict endpoint validator and database-enforced read-only transaction enabled.

```sh
.venv/bin/python scripts/compare_commander_v5.py --user-id OWNER_ID --deck-id DECK_1 --deck-id DECK_2 --deck-id DECK_3 --deck-id DECK_4 --deck-id DECK_5 --deck-id DECK_6
```

6. Review every changed result with the owner: GC differences, supported minimum, mechanical findings, intended versus incidental combos, owner conflicts, evidence age and missing coverage. Do not treat no detected violation or a fresh empty combo result as comprehensive verification. Format legality requires a separate review. Retain the report locally and schedule approved cleanup of imported development records.

No real owner deck export, production database, global activation, v4 binary rollback or deployment was accessed or performed for this report.
