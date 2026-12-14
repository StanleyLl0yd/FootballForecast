"""D4 candidate: actual-time near-kickoff input admission, no forecast writer.

Policy fixed in #304 comments 7692662464 and 7692789856.
The protected caller must verify
immutable exact-schedule lineage, actual observation/issue clocks and known
play status. A normalized claim is not proof of provider serving freshness.
"""
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_future_rpl_identity import _club
from football_forecast.research.m4_future_rpl_source import (
    COMPETITION,
    SEASON,
    _json,
    _utc,
    future_source_rows,
)
from football_forecast.research.m4_window_calendar import MATCHTV_NAMES

_ID = re.compile(r"[A-Za-z0-9_.:-]{2,160}")
_SHA = re.compile(r"[a-f0-9]{64}")
# Minimum lead, maximum lead, maximum age of each status observation.
SLOTS = {
    "T60": (55 * 60, 65 * 60, 120),
    "T1": (45, 75, 10),
}


@dataclass(frozen=True, slots=True)
class ExactSchedule:
    fixture_key: str
    home: str
    away: str
    home_provider_id: str
    away_provider_id: str
    source_match_id: str
    kickoff_at: datetime
    confirmed_at: datetime
    prior_possible_play_at: datetime


@dataclass(frozen=True, slots=True)
class PrematchStatus:
    issuer: str
    fixture_key: str
    kickoff_at: datetime
    observed_at: datetime
    response_sha256: str
    status: str


@dataclass(frozen=True, slots=True)
class StartingXI:
    # IDs must use a common verified player-identity namespace.
    issuer: str
    fixture_key: str
    kickoff_at: datetime
    club: str
    player_ids: tuple[str, ...]
    observed_at: datetime
    response_sha256: str


@dataclass(frozen=True, slots=True)
class SlotAdmission:
    slot: str
    target_at: datetime
    checked_at: datetime
    lead_seconds: float
    lineups_observed: bool


def _is_utc(value):
    return isinstance(value, datetime) and value.tzinfo == UTC


def _matches(pattern, value):
    return type(value) is str and pattern.fullmatch(value) is not None


def _validate_schedule(anchor: ExactSchedule):
    if (not isinstance(anchor, ExactSchedule)
            or not all(_is_utc(t) for t in (anchor.kickoff_at, anchor.confirmed_at,
                                           anchor.prior_possible_play_at))
            or not datetime(2027, 1, 1, tzinfo=UTC) <= anchor.kickoff_at
            < datetime(2027, 7, 1, tzinfo=UTC)
            or anchor.kickoff_at.microsecond or anchor.kickoff_at.second
            or type(anchor.home) is not str or type(anchor.away) is not str
            or anchor.home not in MATCHTV_NAMES or anchor.away not in MATCHTV_NAMES
            or anchor.home == anchor.away
            or anchor.fixture_key != f"rpl-2026-27-{anchor.home}-{anchor.away}"
            or not all(_matches(_ID, v) for v in (anchor.home_provider_id,
                                                 anchor.away_provider_id,
                                                 anchor.source_match_id))
            or anchor.home_provider_id == anchor.away_provider_id
            or anchor.confirmed_at + timedelta(minutes=15) > min(
                anchor.kickoff_at, anchor.prior_possible_play_at)):
        raise DataError("M4_NEAR_KICKOFF_SCHEDULE")


def slot_state(anchor: ExactSchedule, slot: str, now: datetime) -> str:
    """EARLY/DUE/MISSED by actual UTC; missing exact time is not a slot."""
    _validate_schedule(anchor)
    if type(slot) is not str or slot not in SLOTS or not _is_utc(now):
        raise DataError("M4_NEAR_KICKOFF_CLOCK")
    if now < anchor.confirmed_at:
        raise DataError("M4_NEAR_KICKOFF_CLOCK")
    minimum, maximum, _ = SLOTS[slot]
    lead = (anchor.kickoff_at-now).total_seconds()
    if lead > maximum:
        return "EARLY"
    return "DUE" if lead >= minimum else "MISSED"


def admit_openfoot_prematch(
    raw: bytes, anchor: ExactSchedule, observed_at: datetime,
) -> PrematchStatus:
    """Existing bounded Starter current-season day route; no network here."""
    _validate_schedule(anchor)
    if not _is_utc(observed_at) or not anchor.confirmed_at <= observed_at < anchor.kickoff_at:
        raise DataError("M4_NEAR_KICKOFF_CLOCK")
    rows = future_source_rows(raw)
    meta = _json(raw)["meta"]
    scope, pagination = meta.get("scope"), meta.get("pagination")
    if (meta["access"].get("plan") != "starter"
            or meta.get("unavailable") not in (None, [], {})
            or (scope is not None and (
                type(scope) is not dict or scope.get("window") is not None))
            or (pagination is not None and (
                type(pagination) is not dict or pagination.get("next_cursor") not in (None, "")
                or pagination.get("has_more") not in (None, False)
                or pagination.get("hasNextPage") not in (None, False)))):
        raise DataError("M4_NEAR_KICKOFF_SOURCE_SCOPE")
    seen_ids, seen_pairs = set(), set()
    target = None
    for row in rows:
        if (type(row) is not dict or row.get("competitionId") != COMPETITION
                or row.get("season") != SEASON or not _matches(_ID, row.get("id"))
                or row["id"] in seen_ids):
            raise DataError("M4_NEAR_KICKOFF_SOURCE_SCOPE")
        home, away = row.get("homeTeam"), row.get("awayTeam")
        if (type(home) is not dict or type(away) is not dict
                or not _matches(_ID, home.get("id")) or not _matches(_ID, away.get("id"))
                or home["id"] == away["id"]):
            raise DataError("M4_NEAR_KICKOFF_SOURCE_SCOPE")
        pair = (_club(home.get("name")), _club(away.get("name")))
        if pair[0] == pair[1] or pair in seen_pairs:
            raise DataError("M4_NEAR_KICKOFF_SOURCE_SCOPE")
        if _utc(row.get("kickoffAt")).date() != anchor.kickoff_at.date():
            raise DataError("M4_NEAR_KICKOFF_SOURCE_SCOPE")
        seen_ids.add(row["id"])
        seen_pairs.add(pair)
        if row["id"] == anchor.source_match_id or pair == (anchor.home, anchor.away):
            if (row["id"] != anchor.source_match_id or pair != (anchor.home, anchor.away)
                    or home["id"] != anchor.home_provider_id
                    or away["id"] != anchor.away_provider_id):
                raise DataError("M4_NEAR_KICKOFF_IDENTITY")
            target = row
    if target is None or _utc(target.get("kickoffAt")) != anchor.kickoff_at:
        raise DataError("M4_NEAR_KICKOFF_IDENTITY")
    score = target.get("score")
    if (target.get("status") != "scheduled" or target.get("resultKind") is not None
            or any(target.get(k) is not None and target.get(k) is not False for k in (
                "awarded", "technical", "abandoned", "walkover", "cancelled",
                "annulled", "revised",
            ))
            or (score is not None and (
                type(score) is not dict or set(score) != {"home", "away"}
                or any(score[k] is not None for k in ("home", "away"))))):
        raise DataError("M4_NEAR_KICKOFF_STATUS")
    return PrematchStatus(
        "openfoot", anchor.fixture_key, anchor.kickoff_at, observed_at,
        sha256(raw).hexdigest(), "SCHEDULED",
    )


def _status_valid(claim, issuer, status, anchor, now, max_age):
    return (isinstance(claim, PrematchStatus) and claim.issuer == issuer
            and claim.status == status and claim.fixture_key == anchor.fixture_key
            and _is_utc(claim.kickoff_at) and claim.kickoff_at == anchor.kickoff_at
            and _is_utc(claim.observed_at)
            and max(anchor.confirmed_at, now-timedelta(seconds=max_age))
            <= claim.observed_at <= now
            and _matches(_SHA, claim.response_sha256))


def _lineup_valid(claim, club, anchor, now, earliest_observation):
    return (isinstance(claim, StartingXI) and claim.issuer in (
                "official_club", "matchtv_official_attributed")
            and claim.fixture_key == anchor.fixture_key and claim.club == club
            and _is_utc(claim.kickoff_at) and claim.kickoff_at == anchor.kickoff_at
            and _is_utc(claim.observed_at)
            and earliest_observation <= claim.observed_at <= now
            and _matches(_SHA, claim.response_sha256)
            and type(claim.player_ids) is tuple and len(claim.player_ids) == 11
            and all(_matches(_ID, key) for key in claim.player_ids)
            and len(set(claim.player_ids)) == 11)


def admit_near_kickoff(
    anchor: ExactSchedule, slot: str, *, checked_at: datetime,
    openfoot: PrematchStatus, matchtv: PrematchStatus,
    known_play_or_result: bool, lineups: tuple[StartingXI, StartingXI] | None = None,
) -> SlotAdmission:
    """Candidate input receipt only; a server-side write guard is still required.

    MatchTV must explicitly attest pregame status, not merely a calendar clock.
    No adapter/source claim is implicitly trusted by this pure function.
    """
    if slot_state(anchor, slot, checked_at) != "DUE" or known_play_or_result is not False:
        raise DataError("M4_NEAR_KICKOFF_MISSED")
    _, _, age = SLOTS[slot]
    if (not _status_valid(openfoot, "openfoot", "SCHEDULED", anchor, checked_at, age)
            or not _status_valid(matchtv, "matchtv", "NOT_STARTED", anchor, checked_at, age)
            or openfoot.response_sha256 == matchtv.response_sha256):
        raise DataError("M4_NEAR_KICKOFF_STATUS_EVIDENCE")
    if lineups is None:
        raise DataError("M4_NEAR_KICKOFF_LINEUP_REQUIRED")
    earliest = max(anchor.confirmed_at, anchor.kickoff_at-timedelta(minutes=90))
    if slot == "T1":
        # Reconfirm both official XIs at the final slot, including late changes.
        earliest = max(earliest, checked_at-timedelta(seconds=age))
    if (type(lineups) is not tuple or len(lineups) != 2
            or not _lineup_valid(lineups[0], anchor.home, anchor, checked_at, earliest)
            or not _lineup_valid(lineups[1], anchor.away, anchor, checked_at, earliest)
            or set(lineups[0].player_ids) & set(lineups[1].player_ids)):
        raise DataError("M4_NEAR_KICKOFF_LINEUP_EVIDENCE")
    target = anchor.kickoff_at-timedelta(minutes=60 if slot == "T60" else 1)
    return SlotAdmission(
        slot, target, checked_at, (anchor.kickoff_at-checked_at).total_seconds(),
        True,
    )
