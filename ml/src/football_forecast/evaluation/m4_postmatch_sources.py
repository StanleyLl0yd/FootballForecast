"""M4-A6 STRICT private post-match source-claim parsers; NO truth attestation.

These are source-specific shape/identity/played *claims* only. Provider data,
HTTP body, and MatchTV text are all untrusted until an independent protected
worker proves current HTTPS retrieval, authentic OIDC byte time and source
independence. A site's "finished" display can still conceal technical awards.
Never score, write a DB result, approve a model or publish on this evidence.
Only explicitly reviewed prospective RPL 2026/27 rounds. Never inspect the 2025/26 holdout.
"""
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from types import MappingProxyType

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_result_admission import (
    FrozenFixtureIdentity,
    ProviderResultClaim,
)
from football_forecast.research.m4_future_rpl_identity import _club
from football_forecast.research.m4_future_rpl_independent import (
    MATCHTV_NAMES,
    VisibleText,
    matchtv_round_days,
)
from football_forecast.research.m4_future_rpl_source import (
    COMPETITION,
    SEASON,
    _json,
    _utc,
)
from football_forecast.research.m4_rpl_rounds import round_directed

MAX_MATCHTV_BYTES = 8_000_000
MIN_RESULT_AGE = timedelta(minutes=90)
# MatchTV fixture ID crosswalk identified in precommitted round-15 calendar;
# The current-season calendar URL is fixed; never trust provider-supplied links.
MATCHTV_MATCH_IDS = {
    "rpl-2026-27-r15-20261120-1630": "552665053",  # Rostov - Krylya
    "rpl-2026-27-r15-20261121-1000": "552665050",  # Orenburg - Baltika
    "rpl-2026-27-r15-20261121-1215": "552665048",  # Akron - Fakel
    "rpl-2026-27-r15-20261121-1430": "552665047",  # Rubin - Zenit
    "rpl-2026-27-r15-20261121-1645": "552665054",  # CSKA - Akhmat
    "rpl-2026-27-r15-20261122-1100": "552665051",  # Dinamo M - Krasnodar
    "rpl-2026-27-r15-20261122-1330": "552665052",  # Dinamo Mkh - Spartak
    "rpl-2026-27-r15-20261122-1600": "552665049",  # Rodina - Lokomotiv
}
# Populate only after reviewing a future round's exact calendar crosswalk.
_FUTURE_MATCHTV_IDS: dict[int, dict[str, str]] = {}


def postmatch_round_ids(round_number: int):
    if type(round_number) is not int:
        _deny()
    if round_number == 15:
        ids = MATCHTV_MATCH_IDS
    elif 18 <= round_number <= 30 and round_number in _FUTURE_MATCHTV_IDS:
        ids = _FUTURE_MATCHTV_IDS[round_number]
    else:
        _deny()
    directed = round_directed(round_number)
    expected = {
        f"rpl-2026-27-r{round_number}-" +
        datetime.fromisoformat(slot.replace("Z", "+00:00")).strftime("%Y%m%d-%H%M")
        for slot in directed
    }
    if (type(ids) is not dict or set(ids) != expected
            or any(type(value) is not str or re.fullmatch(r"[0-9]{1,20}", value) is None
                   for value in ids.values())
            or len(set(ids.values())) != 8):
        _deny()
    if any(set(ids.values()).intersection(other.values())
           for number, other in {15: MATCHTV_MATCH_IDS, **_FUTURE_MATCHTV_IDS}.items()
           if number != round_number):
        _deny()
    return MappingProxyType(dict(ids))


# Individual MatchTV detail pages contain prior-season H2H rows and MUST
# NOT be fetched. Only the current-season 2026/27 calendar is used.


@dataclass(frozen=True, slots=True)
class A5PostmatchAnchor:
    fixture: FrozenFixtureIdentity
    home_provider_id: str
    away_provider_id: str


def _deny() -> None:
    raise DataError("M4-A6: unverified post-match source/identity/played claim")


def _verify_anchor(anchor: A5PostmatchAnchor, observed_at: datetime, *, round_number=15):
    if (type(anchor) is not A5PostmatchAnchor
            or type(anchor.fixture) is not FrozenFixtureIdentity
            or type(observed_at) is not datetime
            or observed_at.tzinfo != UTC
            or type(anchor.home_provider_id) is not str
            or type(anchor.away_provider_id) is not str
            or not re.fullmatch(r"[A-Za-z0-9_.:-]{2,160}", anchor.home_provider_id)
            or not re.fullmatch(r"[A-Za-z0-9_.:-]{2,160}", anchor.away_provider_id)
            or anchor.home_provider_id == anchor.away_provider_id):
        _deny()
    f = anchor.fixture
    ids = postmatch_round_ids(round_number)
    directed = round_directed(round_number)
    if type(f.kickoff_at) is not datetime or f.kickoff_at.tzinfo != UTC:
        _deny()
    slot = f.kickoff_at.strftime("%Y-%m-%dT%H:%M:%SZ")
    key = f"rpl-2026-27-r{round_number}-" + f.kickoff_at.strftime("%Y%m%d-%H%M")
    if (
        f.fixture_key != key
        or slot not in directed
        or (f.home_club_key, f.away_club_key) != directed[slot]
        or f.competition != "RPL"
        or f.season != SEASON
        or f.kickoff_at.tzinfo != UTC
        or observed_at < f.kickoff_at + MIN_RESULT_AGE
        or key not in ids
    ):
        _deny()
    return f


def _score(home, away):
    if any(type(v) is not int or not 0 <= v <= 20 for v in (home, away)):
        _deny()


class OpenFootObservationRefused(DataError):
    """Fixed diagnostic category, never source content or an identifier."""

    def __init__(self, category):
        self.category = category
        super().__init__("M4-A6 OpenFoot observation refused: " + category)


OPENFOOT_REFUSAL_CATEGORIES = frozenset({
    "JSON", "ENVELOPE", "ACCESS", "COUNT", "EMPTY", "SCOPE", "IDENTITY", "STATUS", "SCORE",
    "IDENTITY_ID_ABSENT", "IDENTITY_REKEY_CANDIDATE", "IDENTITY_ID_AMBIGUOUS",
    "IDENTITY_KICKOFF", "IDENTITY_TEAM_IDS", "IDENTITY_TEAM_NAMES",
})


def _openfoot_refuse(category):
    if category not in OPENFOOT_REFUSAL_CATEGORIES:
        _deny()
    raise OpenFootObservationRefused(category)


def _openfoot_rows(body, max_rows, *, team_page=False):
    try:
        envelope = _json(body)
    except DataError:
        _openfoot_refuse("JSON")
    if (type(envelope) is not dict or set(envelope) != {"data", "meta"}
            or type(envelope["data"]) is not list
            or type(envelope["meta"]) is not dict):
        _openfoot_refuse("ENVELOPE")
    rows, meta = envelope["data"], envelope["meta"]
    if (type(meta.get("access")) is not dict
            or meta["access"].get("authenticated") is not True):
        _openfoot_refuse("ACCESS")
    if (type(meta.get("count")) is not int or meta["count"] != len(rows)
            or len(rows) > max_rows):
        _openfoot_refuse("COUNT")
    if team_page:
        scope, pagination = meta.get("scope"), meta.get("pagination")
        if (meta["access"].get("plan") != "starter"
                or meta.get("unavailable") not in (None, [], {})
                or (scope is not None and (
                    type(scope) is not dict or scope.get("window") is not None))
                or (pagination is not None and (
                    type(pagination) is not dict
                    or pagination.get("next_cursor") not in (None, "")
                    or pagination.get("has_more") not in (None, False)
                    or pagination.get("hasNextPage") not in (None, False)))):
            _openfoot_refuse("SCOPE")
    if not rows:
        _openfoot_refuse("EMPTY" if team_page else "COUNT")
    return rows


def _openfoot_match(match, body, anchor, fixture, observed_at, *, detailed_identity=False):
    if (type(match) is not dict
            or match.get("id") != fixture.source_match_id
            or match.get("competitionId") != COMPETITION
            or match.get("season") != SEASON):
        _openfoot_refuse("IDENTITY")
    try:
        kickoff = _utc(match.get("kickoffAt"))
    except DataError:
        _openfoot_refuse("IDENTITY_KICKOFF" if detailed_identity else "IDENTITY")
    if kickoff != fixture.kickoff_at:
        _openfoot_refuse("IDENTITY_KICKOFF" if detailed_identity else "IDENTITY")
    if (match.get("status") != "finished"
            or match.get("resultKind") not in (None, "played")
            or any(match.get(k) not in (None, False)
                   for k in ("awarded", "technical", "abandoned", "walkover",
                             "cancelled", "annulled", "revised"))):
        _openfoot_refuse("STATUS")
    home, away = match.get("homeTeam"), match.get("awayTeam")
    if type(home) is not dict or type(away) is not dict:
        _openfoot_refuse("IDENTITY")
    if (home.get("id") != anchor.home_provider_id
            or away.get("id") != anchor.away_provider_id):
        _openfoot_refuse("IDENTITY_TEAM_IDS" if detailed_identity else "IDENTITY")
    try:
        home_club, away_club = _club(home.get("name")), _club(away.get("name"))
    except DataError:
        _openfoot_refuse("IDENTITY_TEAM_NAMES" if detailed_identity else "IDENTITY")
    if home_club != fixture.home_club_key or away_club != fixture.away_club_key:
        _openfoot_refuse("IDENTITY_TEAM_NAMES" if detailed_identity else "IDENTITY")
    score = match.get("score")
    if type(score) is not dict or set(score) != {"home", "away"}:
        _openfoot_refuse("SCORE")
    h, a = score["home"], score["away"]
    try:
        _score(h, a)
    except DataError:
        _openfoot_refuse("SCORE")
    return ProviderResultClaim(
        issuer="openfoot", source_fixture_ref=fixture.source_match_id,
        fixture_key=fixture.fixture_key, kickoff_at=fixture.kickoff_at,
        home_club_key=fixture.home_club_key,
        away_club_key=fixture.away_club_key, observed_at=observed_at,
        source_response_sha256=sha256(body).hexdigest(),
        status=("finished" if match.get("resultKind") == "played"
                else "score_displayed_unverified"),
        result_kind=("played" if match.get("resultKind") == "played" else "unknown"),
        home_goals=h, away_goals=a,
    )


def parse_openfoot_score_observation(
    body: bytes, anchor: A5PostmatchAnchor, observed_at: datetime,
) -> ProviderResultClaim:
    """Strict original one-fixture route; UNKNOWN remains UNKNOWN."""
    fixture = _verify_anchor(anchor, observed_at)
    row, = _openfoot_rows(body, 1)
    return _openfoot_match(row, body, anchor, fixture, observed_at)


def parse_openfoot_team_score_observation(
    body: bytes, anchor: A5PostmatchAnchor, observed_at: datetime, *, round_number=15,
) -> ProviderResultClaim:
    """Select the immutable A5 ID from one free Starter current-season club page.

    Validate scope and unique IDs for every row. Non-target outcomes are not
    interpreted; the full response digest still binds the selected claim.
    """
    fixture = _verify_anchor(anchor, observed_at, round_number=round_number)
    rows = _openfoot_rows(body, 30, team_page=True)
    by_id = {}
    same_slot = 0
    for row in rows:
        if (type(row) is not dict or row.get("competitionId") != COMPETITION
                or row.get("season") != SEASON or type(row.get("id")) is not str
                or re.fullmatch(r"[A-Za-z0-9_.:-]{2,160}", row["id"]) is None
                or row["id"] in by_id):
            _openfoot_refuse("SCOPE")
        home, away = row.get("homeTeam"), row.get("awayTeam")
        if (type(home) is not dict or type(away) is not dict
                or any(type(team.get("id")) is not str or re.fullmatch(
                    r"[A-Za-z0-9_.:-]{2,160}", team["id"]) is None
                    for team in (home, away))
                or home["id"] == away["id"]
                or anchor.home_provider_id not in (home["id"], away["id"])):
            _openfoot_refuse("SCOPE")
        if row.get("kickoffAt") is not None:
            try:
                kickoff = _utc(row["kickoffAt"])
            except DataError:
                _openfoot_refuse("SCOPE")
            if not datetime(2026, 7, 1, tzinfo=UTC) <= kickoff < datetime(
                2027, 7, 1, tzinfo=UTC,
            ):
                _openfoot_refuse("SCOPE")
            if (kickoff == fixture.kickoff_at and home["id"] == anchor.home_provider_id
                    and away["id"] == anchor.away_provider_id):
                same_slot += 1
        by_id[row["id"]] = row
    if fixture.source_match_id not in by_id:
        # Diagnostic only: a same-slot row is not a verified replacement ID.
        _openfoot_refuse(
            "IDENTITY_ID_ABSENT" if same_slot == 0 else
            "IDENTITY_REKEY_CANDIDATE" if same_slot == 1 else "IDENTITY_ID_AMBIGUOUS"
        )
    return _openfoot_match(
        by_id[fixture.source_match_id], body, anchor, fixture, observed_at,
        detailed_identity=True,
    )


def parse_openfoot_result_candidate(
    body: bytes, anchor: A5PostmatchAnchor, observed_at: datetime,
) -> ProviderResultClaim:
    """The strict played-claim path; never accepts an undocumented kind."""
    observation = parse_openfoot_score_observation(body, anchor, observed_at)
    if observation.result_kind != "played" or observation.status != "finished":
        _deny()
    return observation


def parse_matchtv_result_candidate(
    body: bytes, anchor: A5PostmatchAnchor, observed_at: datetime, *, round_number=15,
) -> ProviderResultClaim:
    """Parse only the reviewed current-season calendar score *claims*.

    Individual MatchTV detail pages embed historical H2H matches from the
    sealed 2025/26 season, so the protected worker MUST NOT fetch those pages.
    A displayed score does not prove a played rather than an awarded final,
    so output deliberately uses status=score_displayed_unverified and
    result_kind=unknown. The A6 candidate comparator MUST reject it until
    separately authenticated, genuinely played-final evidence exists.
    """
    fixture = _verify_anchor(anchor, observed_at, round_number=round_number)
    directed = round_directed(round_number)
    ids = postmatch_round_ids(round_number)
    days = matchtv_round_days(round_number)
    if type(body) is not bytes or not 512 <= len(body) <= MAX_MATCHTV_BYTES:
        _deny()
    try:
        parser = VisibleText()
        parser.feed(body.decode("utf-8", "strict"))
    except (UnicodeError, ValueError) as exc:
        raise DataError("M4-A6: invalid MatchTV current-season HTML") from exc
    visible = re.sub(r"\s+", " ", " ".join(parser.fragments))
    heading = rf"\bТур\s+{round_number}\b"
    section = re.search(heading + rf"(.*?)\bТур\s+{round_number + 1}\b",
                        visible, re.IGNORECASE)
    if (section is None
            or len(re.findall(heading, visible, re.IGNORECASE)) != 1
            or len(section.group(1)) > 80_000
            or re.search(
                r"техническ|присужд|аннулир|не состоял|отмен[её]н|прерван",
                section.group(1), re.IGNORECASE,
            )):
        _deny()
    round_text = section.group(1)
    markers = [label for label, _ in days]
    if any(round_text.count(marker) != 1 for marker in markers):
        _deny()
    starts = [round_text.index(marker) for marker in markers]
    if starts != sorted(starts):
        _deny()
    by_day = {}
    for i, (_, day) in enumerate(days):
        by_day[day] = round_text[
            starts[i] + len(markers[i]):
            starts[i + 1] if i + 1 < len(starts) else len(round_text)
        ]
    found = {}
    for slot, (home, away) in directed.items():
        expected = datetime.fromisoformat(slot.replace("Z", "+00:00")) + timedelta(hours=3)
        text = by_day.get(expected.date().isoformat(), "")
        # Require scored-link ordering: HOME <home goals> AWAY <away goals>.
        # Reject HOME AWAY HH:MM because even 10:00 could be a kickoff time.
        pair = re.compile(
            r"(?<!\w)" + re.escape(MATCHTV_NAMES[home]) +
            r"\s+(\d{1,2})\s+" + re.escape(MATCHTV_NAMES[away]) +
            r"\s+(\d{1,2})(?!\w)",
            re.IGNORECASE,
        )
        matches = list(pair.finditer(text))
        if len(matches) != 1:
            _deny()
        h, a = int(matches[0].group(1)), int(matches[0].group(2))
        _score(h, a)
        found[slot] = (h, a)
    if set(found) != set(directed):
        _deny()
    home_goals, away_goals = found[
        fixture.kickoff_at.strftime("%Y-%m-%dT%H:%M:%SZ")
    ]
    return ProviderResultClaim(
        issuer="matchtv",
        source_fixture_ref="matchtv:" + ids[fixture.fixture_key],
        fixture_key=fixture.fixture_key, kickoff_at=fixture.kickoff_at,
        home_club_key=fixture.home_club_key,
        away_club_key=fixture.away_club_key, observed_at=observed_at,
        # A calendar score can NEVER, by itself, assert played/finished.
        # Both claims must be separately established before A6 admission.
        source_response_sha256=sha256(body).hexdigest(),
        status="score_displayed_unverified", result_kind="unknown",
        home_goals=home_goals, away_goals=away_goals,
    )
