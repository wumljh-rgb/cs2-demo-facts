# Data contract · cs2facts/v1

[Overview](../README.md) · [简体中文](../README.zh-CN.md)

## Input

Pass one demo per call. Use an object whose keys are event table names, or an object with those tables nested under `events`. A table is a list of row objects. At least one supported table must be present. Every selected row must have a nonnegative integer `tick` up to 2,147,483,647. Input order within each table defines the zero-based source row number. JSON must be UTF-8. Duplicate keys, mixed input shapes and invalid ticks are rejected.

```json
{
  "round_start": [{"tick": 0}],
  "round_freeze_end": [{"tick": 10}],
  "round_end": [{"tick": 50, "winner": 2}],
  "player_hurt": [{
    "tick": 12, "user_steamid": "101", "user_team_num": 3,
    "health": 72, "user_health": 100, "dmg_health": 28,
    "attacker_steamid": "202", "attacker_team_num": 2
  }]
}
```

The optional adapter requests player properties `team_num`, `health` and `is_alive` using `parse_events`. To convert another parser's output, supply the equivalent row columns. Preserve identifiers as exact decimal strings before any conversion to floating point.

| Kind | Supported input table names |
| --- | --- |
| Markers | `round_start`, `round_freeze_end`, `round_end`, `round_officially_ended` |
| Player | `player_spawn`, `player_jump`, `player_footstep`, `player_blind`, `player_hurt`, `player_death` |
| Item and action | `item_pickup`, `item_equip`, `weapon_fire`, `weapon_reload` |
| Objective | `bomb_beginplant`, `bomb_abortplant`, `bomb_planted`, `bomb_begindefuse`, `bomb_abortdefuse`, `bomb_defused`, `bomb_exploded` |

Unsupported table names are counted and dropped. Their contents never enter the report. Other columns, including positions and item names, are outside this projection.

## Output

| Key | Meaning |
| --- | --- |
| `source` | `tables` for programmatic or JSON input, otherwise the adapter and installed parser version. |
| `tables` | Row counts by supported table. An absent table is `null`. An explicitly returned empty table has value `0`. |
| `markers` | Every marker with `tick`, `type` and `row`, including repeats. End rows may also have a normalized `winner_side`, a textual `reason` and a numeric `reason_code`. No score is reconstructed. |
| `windows` | One row per distinct start tick with the 1-based index, start, next start, validated end, usable freeze end and issues. Missing or ambiguous bounds remain null. |
| `events` | One row per supported non-marker input row. Use `(type, row)` to find the source within that same query result. Same-tick ordering by type and row is for display only. |
| `summary` | Status counts, marker counts, player alias count, unresolved subject count, comparable and unequal health pairs, ignored table count. The player count covers observed roles only. |
| `marker_check` | Optional per-type counts and per-tick differences for batch vs single queries. Empty differences mean equal multiplicities among returned rows. Consult `tables` separately for missing batch tables. |
| `tick_rate` | Caller-supplied rate between 0.001 and 1,000,000 inclusive, otherwise null. |

The `--summary` CLI option drops the per-row `markers`, `windows` and `events` sections. It does not change the extraction rules.

## Window assignment

A start tick anchors a search bucket up to, but excluding, the next distinct start. A valid bucket has one start row and exactly one end row strictly later than that start. An end at the next start is never borrowed. Freeze end is usable only if unique, within the bucket and earlier than the valid end.

| Status | Rule |
| --- | --- |
| `boundary` | The event coincides with any start or end tick. This rule takes precedence. |
| `inside` | A valid pair of bounds strictly contains the event. Only this status has a window number. |
| `outside` | The event precedes the first observed start or follows a valid end within its search bucket. |
| `unresolved` | No start is known or a unique valid pair cannot be established. |

`round_officially_ended` is retained as an observation only. Repeated marker rows count all occurrences after the first of the same type and tick. No event rows are collapsed.

With a usable freeze end, `offset_ticks` is the signed difference from it. `phase` describes which side of that tick the event falls on. `offset_seconds` requires an explicit rate and is rounded to six decimals. No rate or anchor is invented.

## Roles and fields

- `roles.user` preserves the parser's subject. `attacker` is projected for hurt, death and blind rows. Death also has an `assister` slot. A slot can contain all unknowns.
- Positive exact unsigned 64-bit identifiers from `<role>_steamid` receive encounter-order aliases such as `P001`. Booleans, zero, floats, strings with leading zeros and invalid identifiers are not bound. Names are never a fallback. Do not join aliases or row positions across exports.
- `<role>_team_num` is normalized to `T`, `CT` or `unknown`. The observed side can change. It never serves as permanent team identity. `<role>_is_alive` must be boolean. Missing or invalid values remain null.
- The numeric health columns and reason codes accept nonnegative integers up to 65,535, including integral floats from a nullable column. `data.health` and `data.dmg_health` are the event values for `player_hurt`. `roles.user.health` is the distinct attached `user_health` property. `health_differs` is null unless both health observations are available.
- No derived kills, assists, scoring cutoff, time of sampling, intent or subjective judgement is supplied. The tool cannot resolve missing identities, marker provenance or official match semantics.
