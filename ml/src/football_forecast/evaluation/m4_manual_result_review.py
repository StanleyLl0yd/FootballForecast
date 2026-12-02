"""Pure bounded manual official result review; never a source receipt or authority."""
import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from json import dumps, loads

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_club_report_review import (
    CLUB_REPORTS,
    MATCH_PROTOCOL_REFERENCES,
    PENDING_KDK_FIXTURES,
    RFS_KDK_ARCHIVE,
    RFS_ROUND15_KDK_AGENDA,
    SECOND_CLUB_REPORTS,
    _guard_fixture,
    _guard_source,
)
from football_forecast.evaluation.m4_kdk_issued_notice import NOTICE_DATE, NOTICE_URL
from football_forecast.evaluation.m4_result_admission import (
    FrozenFixtureIdentity,
    ProviderResultClaim,
)
from football_forecast.research.m4_future_rpl_identity import DIRECTED

SCHEMA = "ff-m4-manual-review-v1"
RFS_APPEAL_ARCHIVE = "https://www.rfs.ru/archive?tags=22"
MAX_INPUT_BYTES = 32768
MAX_KDK_AGE = timedelta(hours=24)
CANDIDATE = "PRIVATE_MANUAL_RESULT_REVIEW_CANDIDATE"
_CLOCK = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\Z")
_NEWS = re.compile(r"https://www[.]rfs[.]ru/news/[0-9]{1,12}\Z")
_EVENTS = ("KICKOFF", "HALF_TIME", "SECOND_HALF", "FULL_TIME")
_FIXTURES = {
    "rpl-2026-27-r15-" + slot[:10].replace("-", "") + "-" + slot[11:16].replace(":", ""):
        (slot, clubs)
    for slot, clubs in DIRECTED.items()
}


@dataclass(frozen=True, slots=True)
class ManualResultReview:
    """A structured-record commitment, never authentication or clearance."""

    fixture_key: str
    classification: str
    manifest_bytes: bytes = field(repr=False)
    manifest_sha256: str
    publisher_authenticated: bool = field(default=False, init=False)
    github_digest_time_attested: bool = field(default=False, init=False)
    played_final_attested: bool = field(default=False, init=False)
    kdk_clearance_attested: bool = field(default=False, init=False)
    settlement_authorized: bool = field(default=False, init=False)
    scoring_authorized: bool = field(default=False, init=False)
    model_approved: bool = field(default=False, init=False)
    publication_authorized: bool = field(default=False, init=False)
    holdout_2025_26_read: bool = field(default=False, init=False)


def _deny():
    raise DataError("M4-A6 manual structured review refused")


def _exact(value, keys):
    if type(value) is not dict or set(value) != set(keys.split()):
        _deny()


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            _deny()
        result[key] = value
    return result


def _clock(value):
    if type(value) is not str or not _CLOCK.fullmatch(value):
        _deny()
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        _deny()


def _date(value):
    if type(value) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        _deny()
    try:
        return date.fromisoformat(value)
    except ValueError:
        _deny()


def _score(value):
    if (
        type(value) is not list or len(value) != 2
        or any(type(v) is not int or not 0 <= v <= 20 for v in value)
    ):
        _deny()


def _routes(key):
    routes = []
    if key in SECOND_CLUB_REPORTS:
        routes.append({CLUB_REPORTS[key], SECOND_CLUB_REPORTS[key]})
    if key in MATCH_PROTOCOL_REFERENCES:
        number, url = MATCH_PROTOCOL_REFERENCES[key]
        routes.append({("rpl_protocol:" + number, url)})
    return routes


def _validate_witness(witness, allowed, clubs, kickoff, inspected_at):
    _exact(witness, "publisher locator reviewedAt status score events goals")
    if (
        type(witness["publisher"]) is not str or type(witness["locator"]) is not str
        or (witness["publisher"], witness["locator"]) not in allowed
        or not kickoff + timedelta(minutes=90)
        <= _clock(witness["reviewedAt"]) <= inspected_at
        or witness["status"] not in (
            "PLAYED_FULL_TIME", "UNKNOWN", "AWARDED", "ABANDONED", "REVISED",
        )
    ):
        _deny()
    _score(witness["score"])
    events, goals = witness["events"], witness["goals"]
    if (
        type(events) is not list or len(events) > 4
        or any(type(event) is not str or event not in _EVENTS for event in events)
        or len(set(events)) != len(events)
        or type(goals) is not list or len(goals) > 40
    ):
        _deny()
    for goal in goals:
        if type(goal) is not list or len(goal) != 3 or goal[0] not in clubs:
            _deny()
        _score(goal[1:])


def _validate_discipline(value, kickoff, inspected_at):
    _exact(value, "scopeFrom scopeThrough reviewedAt archive appealArchive coverage documents")
    start, through, reviewed = (
        _clock(value[k]) for k in ("scopeFrom", "scopeThrough", "reviewedAt")
    )
    if (
        start != kickoff or not kickoff <= through <= reviewed <= inspected_at
        or reviewed - through > timedelta(minutes=5)
        or value["archive"] != RFS_KDK_ARCHIVE
        or value["appealArchive"] != RFS_APPEAL_ARCHIVE
        or value["coverage"] not in ("COMPLETE_AS_OF_REVIEW", "INCOMPLETE")
        or type(value["documents"]) is not list or len(value["documents"]) > 32
    ):
        _deny()
    seen = set()
    for doc in value["documents"]:
        _exact(doc, "locator kind publishedDate disposition")
        url, kind, disposition = (doc[k] for k in ("locator", "kind", "disposition"))
        published = _date(doc["publishedDate"])
        if (
            type(url) is not str or not _NEWS.fullmatch(url) or url in seen
            or not kickoff.date() <= published <= through.date()
            or kind not in ("AGENDA", "DECISION", "APPEAL")
            or disposition not in (
                "HEARING_ANNOUNCED", "SANCTIONS_ONLY", "NO_RESULT_CHANGE",
                "UNRELATED", "PENDING", "ADVERSE", "AMBIGUOUS",
            )
            or (kind == "AGENDA" and disposition not in (
                "HEARING_ANNOUNCED", "UNRELATED", "PENDING", "AMBIGUOUS",
            ))
            or (kind != "AGENDA" and disposition == "HEARING_ANNOUNCED")
            or (url == RFS_ROUND15_KDK_AGENDA and (
                kind != "AGENDA" or published != date(2026, 11, 23)
            ))
            or (url == NOTICE_URL and (kind != "DECISION" or published != NOTICE_DATE))
        ):
            _deny()
        seen.add(url)


def _validate_row(row, inspected_at):
    _exact(row, "fixtureKey season round kickoffAt homeClub awayClub "
                "publisherProvenance witnesses discipline")
    key = row["fixtureKey"]
    if type(key) is not str or key not in _FIXTURES:
        _deny()
    slot, clubs = _FIXTURES[key]
    kickoff = _clock(row["kickoffAt"])
    if (
        row["season"] != "2026/27" or type(row["round"]) is not int or row["round"] != 15
        or row["kickoffAt"] != slot
        or (row["homeClub"], row["awayClub"]) != clubs
        or row["publisherProvenance"] not in ("REVIEWED_INDEPENDENT", "UNRESOLVED")
        or type(row["witnesses"]) is not list or len(row["witnesses"]) > 2
    ):
        _deny()
    allowed = {CLUB_REPORTS[key]}.union(*_routes(key))
    seen = set()
    for witness in row["witnesses"]:
        _validate_witness(witness, allowed, clubs, kickoff, inspected_at)
        if witness["publisher"] in seen:
            _deny()
        seen.add(witness["publisher"])
    if row["discipline"] is not None:
        _validate_discipline(row["discipline"], kickoff, inspected_at)


def parse_manual_review_batch(raw: str, inspected_at: datetime) -> dict[str, dict]:
    """Strict private input. Missing fixtures remain unreviewed, never scored."""
    if (
        type(inspected_at) is not datetime or inspected_at.tzinfo != UTC
        or type(raw) is not str or not raw.isascii()
        or not 1 <= len(raw) <= MAX_INPUT_BYTES
    ):
        _deny()
    try:
        data = loads(raw, object_pairs_hook=_unique_pairs)
    except (ValueError, RecursionError):
        _deny()
    _exact(data, "schema method reviewerConfirmed reviews")
    if (
        data["schema"] != SCHEMA or data["method"] != "MANUAL_DIRECT_REVIEW"
        or data["reviewerConfirmed"] is not True
        or type(data["reviews"]) is not list or not 1 <= len(data["reviews"]) <= 8
    ):
        _deny()
    result = {}
    for row in data["reviews"]:
        _validate_row(row, inspected_at)
        key = row["fixtureKey"]
        if key in result:
            _deny()
        result[key] = row
    return result


def _complete_goals(witness, clubs):
    running = [0, 0]
    for credited, home, away in witness["goals"]:
        running[clubs.index(credited)] += 1
        if [home, away] != running:
            return False
    return running == witness["score"]


def _classify(row, score, inspected_at):
    key, witnesses = row["fixtureKey"], row["witnesses"]
    provided = {(w["publisher"], w["locator"]) for w in witnesses}
    if provided not in _routes(key) or row["publisherProvenance"] != "REVIEWED_INDEPENDENT":
        return "PRIVATE_MANUAL_WITNESS_INCOMPLETE"
    if any(w["status"] != "PLAYED_FULL_TIME" or tuple(w["events"]) != _EVENTS
           for w in witnesses):
        return "PRIVATE_MANUAL_PLAY_UNRESOLVED"
    clubs = (row["homeClub"], row["awayClub"])
    if any(w["score"] != score or not _complete_goals(w, clubs) for w in witnesses):
        return "PRIVATE_MANUAL_WITNESS_CONTRADICTORY"
    if len(witnesses) == 2 and witnesses[0]["goals"] != witnesses[1]["goals"]:
        return "PRIVATE_MANUAL_WITNESS_CONTRADICTORY"
    kdk = row["discipline"]
    if kdk is None:
        return "PRIVATE_MANUAL_KDK_UNRESOLVED"
    docs = {doc["locator"]: doc for doc in kdk["documents"]}
    if any(doc["disposition"] == "ADVERSE" for doc in docs.values()):
        return "PRIVATE_MANUAL_KDK_ADVERSE"
    if (
        kdk["coverage"] != "COMPLETE_AS_OF_REVIEW"
        or any(doc["disposition"] in ("PENDING", "AMBIGUOUS") for doc in docs.values())
        or any(doc["disposition"] == "HEARING_ANNOUNCED" and (
            url != RFS_ROUND15_KDK_AGENDA or key not in PENDING_KDK_FIXTURES
        ) for url, doc in docs.items())
    ):
        return "PRIVATE_MANUAL_KDK_UNRESOLVED"
    if key in PENDING_KDK_FIXTURES and (
        docs.get(RFS_ROUND15_KDK_AGENDA, {}).get("disposition") != "HEARING_ANNOUNCED"
        or docs.get(NOTICE_URL, {}).get("disposition") != "SANCTIONS_ONLY"
    ):
        return "PRIVATE_MANUAL_KDK_UNRESOLVED"
    through = _clock(kdk["scopeThrough"])
    if (
        inspected_at - through > MAX_KDK_AGE
        or any(_clock(w["reviewedAt"]) > through for w in witnesses)
    ):
        return "PRIVATE_MANUAL_KDK_STALE"
    return CANDIDATE


def assess_manual_result_review(
    fixture: FrozenFixtureIdentity,
    primary: ProviderResultClaim,
    corroboration: ProviderResultClaim,
    row: dict,
    inspected_at: datetime,
) -> ManualResultReview:
    """Compare untrusted manual facts; protected owner/provider checks remain separate."""
    _guard_fixture(fixture, inspected_at)
    _guard_source(fixture, primary, "openfoot", inspected_at)
    _guard_source(fixture, corroboration, "matchtv", inspected_at)
    _validate_row(row, inspected_at)
    if (
        row["fixtureKey"] != fixture.fixture_key
        or primary.source_response_sha256 == corroboration.source_response_sha256
        or (primary.home_goals, primary.away_goals) != (
            corroboration.home_goals, corroboration.away_goals
        )
    ):
        _deny()
    state = _classify(row, [primary.home_goals, primary.away_goals], inspected_at)
    facts = {**row, "witnesses": sorted(row["witnesses"], key=lambda w: w["publisher"])}
    if row["discipline"] is not None:
        facts["discipline"] = {
            **row["discipline"],
            "documents": sorted(row["discipline"]["documents"], key=lambda d: d["locator"]),
        }
    manifest = dumps({
        "schema": SCHEMA, "method": "MANUAL_DIRECT_REVIEW",
        "classification": state, "sourceMatchId": fixture.source_match_id,
        "inspectedAt": inspected_at.isoformat(timespec="microseconds"),
        "manualFacts": facts,
        "providerClaims": [
            {
                "issuer": claim.issuer, "sourceFixtureRef": claim.source_fixture_ref,
                "bodySha256": claim.source_response_sha256,
                "observedAt": claim.observed_at.isoformat(timespec="microseconds"),
                "score": [claim.home_goals, claim.away_goals],
                "status": claim.status, "resultKind": claim.result_kind,
            }
            for claim in (primary, corroboration)
        ],
    }, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return ManualResultReview(fixture.fixture_key, state, manifest, sha256(manifest).hexdigest())


def make_manual_review_template() -> dict:
    """Blank all-cohort checklist, deliberately invalid until actually reviewed.

    No real match scores, review clocks or clearance claims are prefilled.
    A reviewer may delete any unreviewed row or witness rather than invent facts.
    """
    rows = []
    for key, (slot, (home, away)) in sorted(_FIXTURES.items()):
        routes = _routes(key)
        sources = routes[0] if routes else {CLUB_REPORTS[key]}
        documents = []
        if key in PENDING_KDK_FIXTURES:
            documents = [
                {
                    "locator": RFS_ROUND15_KDK_AGENDA, "kind": "AGENDA",
                    "publishedDate": "2026-11-23", "disposition": "AMBIGUOUS",
                },
                {
                    "locator": NOTICE_URL, "kind": "DECISION",
                    "publishedDate": NOTICE_DATE.isoformat(), "disposition": "AMBIGUOUS",
                },
            ]
        rows.append({
            "fixtureKey": key, "season": "2026/27", "round": 15,
            "kickoffAt": slot, "homeClub": home, "awayClub": away,
            "publisherProvenance": "UNRESOLVED",
            "witnesses": [
                {
                    "publisher": publisher, "locator": locator, "reviewedAt": None,
                    "status": "UNKNOWN", "score": None, "events": [], "goals": [],
                }
                for publisher, locator in sorted(sources)
            ],
            "discipline": {
                "scopeFrom": slot, "scopeThrough": None, "reviewedAt": None,
                "archive": RFS_KDK_ARCHIVE, "appealArchive": RFS_APPEAL_ARCHIVE,
                "coverage": "INCOMPLETE", "documents": documents,
            },
        })
    return {
        "schema": SCHEMA, "method": "MANUAL_DIRECT_REVIEW",
        "reviewerConfirmed": False, "reviews": rows,
    }
