import csv
import hashlib
import io
import json
from bisect import bisect_left, bisect_right
from math import isfinite
from pathlib import Path
from statistics import mean, median

import rag_index


METRIC_COLUMNS = {
    "hard_hit_percent": "hard_hit_percent",
    "barrel_percent": "barrel_batted_rate",
    "adjusted_exit_velocity_mph": "avg_hyper_speed",
    "strikeout_percent": "k_percent",
    "launch_angle_sweet_spot_percent": "sweet_spot_percent",
    "whiff_percent": "whiff_percent",
    "swing_percent": "swing_percent",
    "chase_percent": "oz_swing_percent",
}
METRIC_NAMES_BY_COLUMN = {column: metric for metric, column in METRIC_COLUMNS.items()}
CONTACT_COLUMNS = ("k_percent", "whiff_percent")
STYLE_COLUMNS = {
    "power": ("barrel_batted_rate", "hard_hit_percent", "avg_hyper_speed"),
    "contact": CONTACT_COLUMNS,
    "contact_low_swing": CONTACT_COLUMNS,
    "mid_range": ("sweet_spot_percent",),
}


def _number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if isfinite(number) else None


def _read_players(reader, columns):
    players = {}
    for row in reader:
        player_id = int(row["player_id"])
        plate_appearances = int(row["pa"])
        raw_name = row["last_name, first_name"].strip()
        if player_id in players or player_id < 1 or plate_appearances < 0 or not raw_name:
            raise ValueError("Invalid or duplicate player record")

        last, separator, first = raw_name.partition(",")
        name = f"{first.strip()} {last.strip()}" if separator else raw_name
        metrics = {metric: _number(row[column]) for metric, column in columns.items()}
        whiff = metrics.get("whiff_percent")
        if whiff is not None:
            metrics["contact_percent"] = round(100 - whiff, 2)
        players[player_id] = {
            "player_id": player_id,
            "player_name": name,
            "plate_appearances": plate_appearances,
            "metrics": metrics,
        }
    return list(players.values())


def _average_ranks(players, metrics, direction):
    values = {
        metric: sorted(direction * player["metrics"][metric] for player in players)
        for metric in metrics
    }
    ranks = {}
    for player in players:
        metric_ranks = []
        for metric, ordered in values.items():
            value = direction * player["metrics"][metric]
            # Tied values share the average of their one-based ranks.
            metric_ranks.append((bisect_left(ordered, value) + bisect_right(ordered, value) + 1) / 2)
        ranks[player["player_id"]] = mean(metric_ranks)
    return ranks


def _cohort(players):
    medians = {}
    for metric in METRIC_COLUMNS.keys() | {"zone_swing_percent", "contact_percent"}:
        values = [
            value for player in players
            if (value := player["metrics"].get(metric)) is not None
        ]
        if values:
            medians[metric] = median(values)
    appearances = [player["plate_appearances"] for player in players]
    return {
        "player_count": len(players),
        "observed_pa_range": [min(appearances), max(appearances)],
        "medians": medians,
    }


def find_reference_player(criteria, limit=10, *, stats_path):
    """Rank MLB batters using a Savant CSV path configured by the agent host."""
    if type(limit) is not int or not 1 <= limit <= 10:
        return {"status": "invalid_input", "message": "Use a limit of 1 to 10."}
    if not isinstance(criteria, dict):
        return {"status": "invalid_input", "message": "Supply a style or metric."}

    style = criteria.get("style")
    metric = criteria.get("metric")
    direction = criteria.get("direction", "desc")
    if set(criteria) == {"style"} and isinstance(style, str) and style in STYLE_COLUMNS:
        required_columns = STYLE_COLUMNS[style]
        required_metrics = tuple(METRIC_NAMES_BY_COLUMN[column] for column in required_columns)
    elif (
        "metric" in criteria
        and set(criteria) <= {"metric", "direction"}
        and isinstance(metric, str)
        and metric in METRIC_COLUMNS
        and direction in ("asc", "desc")
    ):
        required_metrics = (metric,)
        required_columns = (METRIC_COLUMNS[metric],)
    else:
        return {"status": "invalid_input", "message": "Choose one supported style or metric and sort direction."}

    source_path = Path(stats_path)
    try:
        contents = source_path.read_bytes()
        reader = csv.DictReader(io.StringIO(contents.decode("utf-8-sig"), newline=""), strict=True)
        headers = set(reader.fieldnames or ())
        if not {"last_name, first_name", "player_id", "pa"} <= headers:
            return {"status": "invalid_dataset", "message": "The CSV is missing required player columns."}
        needed = required_columns + (("swing_percent",) if style == "contact_low_swing" else ())
        missing = [column for column in needed if column not in headers]
        if missing:
            return {"status": "metric_unavailable", "missing_columns": missing}
        columns = {
            key: column for key, column in (METRIC_COLUMNS | {"zone_swing_percent": "z_swing_percent"}).items()
            if column in headers
        }
        players = _read_players(reader, columns)
    except OSError:
        return {"status": "dataset_unavailable", "message": "The configured CSV could not be read."}
    except (csv.Error, ValueError, TypeError, AttributeError):
        return {"status": "invalid_dataset", "message": "The CSV contains an invalid player record."}

    eligible = [
        player for player in players
        if player["plate_appearances"] > 0
        and all(player["metrics"][key] is not None for key in required_metrics)
    ]
    if not eligible:
        return {"status": "no_eligible_players"}

    if style in ("power", "contact", "contact_low_swing"):
        ranks = _average_ranks(eligible, required_metrics, -1 if style == "power" else 1)
        ordered = sorted(eligible, key=lambda player: (ranks[player["player_id"]], player["player_id"]))
        denominator = len(ordered) - 1
        for position, player in enumerate(ordered, 1):
            rank = ranks[player["player_id"]]
            player["ranking_value"] = round(100 * (len(ordered) - rank) / denominator, 2) if denominator else 100.0
            if style != "power":
                player["contact_rank"] = position
        ranking_metric = "power_score" if style == "power" else "contact_score"
        if style == "contact_low_swing":
            ordered = [player for player in ordered[:10] if player["metrics"]["swing_percent"] is not None]
            ordered.sort(key=lambda player: (player["metrics"]["swing_percent"], player["contact_rank"]))
            ranking_metric = "swing_percent"
            for player in ordered:
                player["contact_score"] = player["ranking_value"]
                player["ranking_value"] = player["metrics"][ranking_metric]
    else:
        ranking_metric = required_metrics[0]
        sign = 1 if direction == "asc" else -1
        ordered = sorted(
            eligible, key=lambda player: (sign * player["metrics"][ranking_metric], player["player_id"])
        )
        for player in ordered:
            player["ranking_value"] = player["metrics"][ranking_metric]

    if not ordered:
        return {"status": "no_eligible_players"}
    results = ordered[:limit]
    for rank, player in enumerate(results, 1):
        player["rank"] = rank

    checksum = hashlib.sha256(contents).hexdigest()
    evidence_key = json.dumps([checksum, criteria, limit], sort_keys=True)
    return {
        "status": "ok",
        "criteria": criteria,
        "ranking_metric": ranking_metric,
        "cohort": _cohort(eligible),
        "source": {"file": source_path.name, "sha256": checksum},
        "evidence_id": f"savant-{hashlib.sha256(evidence_key.encode()).hexdigest()[:16]}",
        "players": results,
    }


# --------------------------------------------------------------------------
# get_player_metrics
# --------------------------------------------------------------------------
# metric name -> (CSV column, favorable direction for a hitter, unit)
PLAYER_METRICS = {
    "hard_hit_percent": ("hard_hit_percent", "higher", "% of batted balls hit 95+ mph"),
    "barrel_percent": ("barrel_batted_rate", "higher", "% of batted-ball events"),
    "adjusted_exit_velocity_mph": ("avg_hyper_speed", "higher", "mph"),
    "strikeout_percent": ("k_percent", "lower", "% of plate appearances"),
    "launch_angle_sweet_spot_percent": ("sweet_spot_percent", "higher", "% of batted balls at 8-32 degrees"),
    "whiff_percent": ("whiff_percent", "lower", "% of swings"),
    "home_runs": ("home_run", "higher", "home runs"),
}
QUALIFYING_PA_PER_GAME = 3.1
REGULAR_SEASON_GAMES = 162
NAME_SUFFIXES = {"jr", "sr", "ii", "iii", "iv"}


def _name_tokens(text):
    import unicodedata

    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return frozenset(t for t in "".join(c if c.isalnum() else " " for c in ascii_text).split()
                     if t not in NAME_SUFFIXES)


def _player_aliases():
    """Nicknames and alternate spellings kept in RAG_chunk.PLAYERS (e.g. PCA)."""
    try:
        from RAG_chunk import PLAYERS, SUBJECT_ONLY_ALIASES
    except ImportError:
        return {}
    aliases = {}
    for canonical, names in PLAYERS.items():
        for alias in [*names, *SUBJECT_ONLY_ALIASES.get(canonical, [])]:
            aliases.setdefault(_name_tokens(alias), canonical)
    return aliases


def _match_players(name, rows):
    tokens = _name_tokens(name)
    if not tokens:
        return []
    exact = [r for r in rows if r["tokens"] == tokens]
    if exact:
        return exact
    partial = [r for r in rows if tokens <= r["tokens"]]  # "Ohtani", "Lee"
    if partial:
        return partial
    canonical = _player_aliases().get(tokens)  # "PCA" -> Pete Crow-Armstrong
    return [r for r in rows if canonical and r["tokens"] == _name_tokens(canonical)]


def _benchmark(value, values, favorable):
    """Where one value sits in its same-season cohort."""
    from statistics import quantiles

    ordered = sorted(values)
    q1, q2, q3 = quantiles(ordered, n=4, method="inclusive") if len(ordered) > 1 else (ordered[0],) * 3
    below = bisect_left(ordered, value)
    ties = bisect_right(ordered, value) - below
    percentile = round(100 * (below + 0.5 * ties) / len(ordered), 1)
    if favorable is None:
        # No better/worse direction (e.g. swing length): describe position only.
        better = len(ordered) - bisect_right(ordered, value)  # rank 1 = highest value
        position = percentile
        bands = ("highest quartile", "above median", "below median", "lowest quartile")
    else:
        better = len(ordered) - bisect_right(ordered, value) if favorable == "higher" else below
        position = percentile if favorable == "higher" else round(100 - percentile, 1)
        bands = ("top quartile", "above median", "below median", "bottom quartile")
    band = bands[0] if position >= 75 else bands[1] if position >= 50 else bands[2] if position >= 25 else bands[3]
    return {
        "rank": better + 1,  # 1 = most favorable (or highest, when no direction); ties share
        "of": len(ordered),
        "percentile": percentile,  # share of the cohort with a lower raw value
        "band": band,
        "cohort": {"min": ordered[0], "p25": round(q1, 4), "median": round(q2, 4),
                   "p75": round(q3, 4), "max": ordered[-1]},
    }


def get_player_metrics(player_name, player_id=None, season=2026, *, stats_path):
    """Look up one batter in the Savant CSV with same-season cohort benchmarks."""
    if not isinstance(player_name, str) or not player_name.strip():
        return {"status": "invalid_input", "message": "Supply the player's name."}
    if player_id is not None and (type(player_id) is not int or player_id < 1):
        return {"status": "invalid_input", "message": "player_id must be a positive integer."}
    if type(season) is not int or season < 2015:
        return {"status": "invalid_input", "message": "season must be an integer from 2015 on."}

    source_path = Path(stats_path)
    try:
        contents = source_path.read_bytes()
        reader = csv.DictReader(io.StringIO(contents.decode("utf-8-sig"), newline=""), strict=True)
        headers = set(reader.fieldnames or ())
        if not {"last_name, first_name", "player_id", "pa", "year"} <= headers:
            return {"status": "invalid_dataset", "message": "The CSV is missing required player columns."}
        rows = []
        for raw in reader:
            last, separator, first = raw["last_name, first_name"].strip().partition(",")
            name = f"{first.strip()} {last.strip()}" if separator else last.strip()
            rows.append({
                "player_id": int(raw["player_id"]),
                "player_name": name,
                "season": int(raw["year"]),
                "plate_appearances": int(raw["pa"]),
                "tokens": _name_tokens(name),
                "values": {metric: _number(raw.get(column)) for metric, (column, _, _) in PLAYER_METRICS.items()},
            })
    except OSError:
        return {"status": "dataset_unavailable", "message": "The configured CSV could not be read."}
    except (csv.Error, ValueError, TypeError, AttributeError):
        return {"status": "invalid_dataset", "message": "The CSV contains an invalid player record."}

    checksum = hashlib.sha256(contents).hexdigest()
    seasons = sorted({r["season"] for r in rows})
    source = {"file": source_path.name, "sha256": checksum, "provider": "Baseball Savant",
              "seasons_in_export": seasons}
    cohort_rows = [r for r in rows if r["season"] == season]
    if not cohort_rows:
        return {"status": "season_unavailable", "season": season, "available_seasons": seasons,
                "source": source}
    for row in cohort_rows:
        hr = row["values"]["home_runs"]
        row["values"]["home_runs_per_pa"] = (
            round(hr / row["plate_appearances"], 4) if hr is not None and row["plate_appearances"] else None)
    appearances = [r["plate_appearances"] for r in cohort_rows]
    cohort = {"season": season, "player_count": len(cohort_rows),
              "observed_pa_range": [min(appearances), max(appearances)]}

    if player_id is not None:
        matches = [r for r in cohort_rows if r["player_id"] == player_id]
        if matches and not _match_players(player_name, matches):
            return {"status": "id_name_mismatch", "player_id": player_id,
                    "export_name": matches[0]["player_name"], "requested_name": player_name}
    else:
        matches = _match_players(player_name, cohort_rows)

    if not matches:
        # Absence is not proof of a PA shortfall: the export may be filtered
        # by other criteria, so no shortfall is claimed here.
        return {"status": "player_not_found", "requested_name": player_name, "season": season,
                "cohort": cohort, "source": source,
                "message": f"{player_name!r} is not among the {len(cohort_rows)} batters in this export."}
    if len(matches) > 1:
        return {"status": "ambiguous", "requested_name": player_name, "season": season,
                "candidates": [{"player_id": r["player_id"], "player_name": r["player_name"],
                                "plate_appearances": r["plate_appearances"]} for r in matches]}

    player = matches[0]
    metric_specs = dict(PLAYER_METRICS)
    metric_specs["home_runs_per_pa"] = ("home_run / pa", "higher", "home runs per plate appearance")
    metrics, missing = {}, []
    for metric, (column, favorable, unit) in metric_specs.items():
        value = player["values"].get(metric)
        entry = {"value": value, "unit": unit, "favorable": favorable}
        if value is None:
            missing.append(metric)
        else:
            cohort_values = [v for r in cohort_rows if (v := r["values"].get(metric)) is not None]
            entry.update(_benchmark(value, cohort_values, favorable))
        metrics[metric] = entry
    hr_per_pa = player["values"].get("home_runs_per_pa")
    if hr_per_pa:
        metrics["home_runs_per_pa"]["pa_per_home_run"] = round(1 / hr_per_pa, 1)

    threshold = round(QUALIFYING_PA_PER_GAME * REGULAR_SEASON_GAMES)
    evidence_key = json.dumps([checksum, player["player_id"], season], sort_keys=True)
    return {
        "status": "ok",
        "player": {"player_id": player["player_id"], "player_name": player["player_name"],
                   "season": season, "plate_appearances": player["plate_appearances"]},
        "plate_appearance_check": {
            "qualifying_threshold": threshold,
            "basis": f"{QUALIFYING_PA_PER_GAME} PA per team game x {REGULAR_SEASON_GAMES} games",
            "meets_threshold": player["plate_appearances"] >= threshold,
        },
        "metrics": metrics,
        "missing_metrics": missing,
        "cohort": cohort,
        "source": source,
        "evidence_id": f"savant-{hashlib.sha256(evidence_key.encode()).hexdigest()[:16]}",
    }


get_player_metric = get_player_metrics  # alias for the name used in the design notes


# --------------------------------------------------------------------------
# get_bat_tracking_metrics
# --------------------------------------------------------------------------
# metric -> (CSV column, favorable direction or None, unit)
BAT_TRACKING_METRICS = {
    "avg_bat_speed_mph": ("avg_bat_speed", "higher", "mph"),
    "swing_length_ft": ("swing_length", None, "ft"),
    "attack_angle_deg": ("attack_angle", None, "degrees"),
    "swing_path_tilt_deg": ("swing_tilt", None, "degrees"),
}
BAT_TRACKING_PATH = Path(__file__).resolve().parent / "bat_tracking.csv"


def get_bat_tracking_metrics(player_name, player_id=None, season=2026, *, tracking_path=BAT_TRACKING_PATH):
    """Look up one batter's Statcast bat-tracking and swing-path averages."""
    if not isinstance(player_name, str) or not player_name.strip():
        return {"status": "invalid_input", "message": "Supply the player's name."}
    if player_id is not None and (type(player_id) is not int or player_id < 1):
        return {"status": "invalid_input", "message": "player_id must be a positive integer."}
    if type(season) is not int or season < 2023:
        return {"status": "invalid_input", "message": "season must be an integer from 2023 on."}

    path = Path(tracking_path)
    source_info_path = path.with_name(path.stem + ".source.json")
    try:
        contents = path.read_bytes()
        source_info = json.loads(source_info_path.read_text()) if source_info_path.exists() else {}
        reader = csv.DictReader(io.StringIO(contents.decode("utf-8-sig"), newline=""), strict=True)
        if not {"last_name, first_name", "player_id", "year", "competitive_swings"} <= set(reader.fieldnames or ()):
            return {"status": "invalid_dataset", "message": "The bat-tracking CSV is missing required columns."}
        rows = []
        for raw in reader:
            last, separator, first = raw["last_name, first_name"].strip().partition(",")
            name = f"{first.strip()} {last.strip()}" if separator else last.strip()
            rows.append({
                "player_id": int(raw["player_id"]), "player_name": name, "season": int(raw["year"]),
                "competitive_swings": int(raw["competitive_swings"]), "tokens": _name_tokens(name),
                "values": {m: _number(raw.get(col)) for m, (col, _, _) in BAT_TRACKING_METRICS.items()},
            })
    except OSError:
        return {"status": "dataset_unavailable", "message": "The bat-tracking CSV could not be read."}
    except (csv.Error, ValueError, TypeError, AttributeError):
        return {"status": "invalid_dataset", "message": "The bat-tracking CSV contains an invalid record."}

    checksum = hashlib.sha256(contents).hexdigest()
    seasons = sorted({r["season"] for r in rows})
    urls = source_info.get("urls", {})
    source = {"file": path.name, "sha256": checksum, "provider": source_info.get("provider", "Baseball Savant"),
              "seasons_in_export": seasons, "population": source_info.get("population"),
              "downloaded": source_info.get("downloaded"),
              "leaderboard_urls": [u for k, u in urls.items() if k != "player_page"] or None}
    cohort_rows = [r for r in rows if r["season"] == season]
    if not cohort_rows:
        return {"status": "season_unavailable", "season": season, "available_seasons": seasons,
                "message": f"No bat-tracking data for {season} in this project.", "source": source}

    if player_id is not None:
        matches = [r for r in cohort_rows if r["player_id"] == player_id]
        if matches and not _match_players(player_name, matches):
            return {"status": "id_name_mismatch", "player_id": player_id,
                    "export_name": matches[0]["player_name"], "requested_name": player_name}
    else:
        matches = _match_players(player_name, cohort_rows)
    if not matches:
        return {"status": "no_tracking_coverage", "requested_name": player_name, "season": season,
                "message": (f"{player_name!r} has no {season} bat-tracking entry here. The file covers "
                            f"{len(cohort_rows)} batters who met Savant's qualified competitive-swing "
                            f"minimum; the reason this player is absent is not recorded."),
                "source": source}
    if len(matches) > 1:
        return {"status": "ambiguous", "requested_name": player_name, "season": season,
                "candidates": [{"player_id": r["player_id"], "player_name": r["player_name"],
                                "competitive_swings": r["competitive_swings"]} for r in matches]}

    player = matches[0]
    metrics, missing = {}, []
    for metric, (_, favorable, unit) in BAT_TRACKING_METRICS.items():
        value = player["values"][metric]
        entry = {"value": value, "unit": unit, "favorable": favorable, "sample": "competitive swings",
                 "sample_count": player["competitive_swings"]}
        if value is None:
            missing.append(metric)
        else:
            cohort_values = [v for r in cohort_rows if (v := r["values"][metric]) is not None]
            entry.update(_benchmark(value, cohort_values, favorable))
        metrics[metric] = entry

    player_page = urls.get("player_page", "https://baseballsavant.mlb.com/savant-player/{player_id}")
    source["player_url"] = player_page.format(player_id=player["player_id"])
    evidence_key = json.dumps([checksum, player["player_id"], season, "bat-tracking"], sort_keys=True)
    return {
        "status": "ok",
        "player": {"player_id": player["player_id"], "player_name": player["player_name"],
                   "season": season, "competitive_swings": player["competitive_swings"]},
        "metrics": metrics,
        "missing_metrics": missing,
        "cohort": {"season": season, "player_count": len(cohort_rows)},
        "source": source,
        "evidence_id": f"savant-{hashlib.sha256(evidence_key.encode()).hexdigest()[:16]}",
    }


# --------------------------------------------------------------------------
# RAG_Retrieval
# --------------------------------------------------------------------------
_RAG_CACHE = {}


def load_rag_index(index_dir=None, chunks_path=None):
    """Load the RAG index once per process; reload if its files change on disk."""
    index_dir = Path(index_dir or rag_index.DEFAULT_INDEX_DIR)
    chunks_path = Path(chunks_path or rag_index.DEFAULT_CHUNKS)
    files = (index_dir / "manifest.json", index_dir / "embeddings.npy", chunks_path)
    stamp = tuple(path.stat().st_mtime_ns if path.exists() else None for path in files)
    key = (str(index_dir), str(chunks_path))
    cached = _RAG_CACHE.get(key)
    if cached is None or cached[0] != stamp:
        _RAG_CACHE[key] = (stamp, rag_index.RagIndex.load(index_dir, chunks_path))
    return _RAG_CACHE[key][1]


def RAG_Retrieval(query, content_types=None, player_name=None, player_level=None,
                  available_equipment=None, top_k=8, *, index_dir=None, chunks_path=None):
    """Search the baseball hitting index built from chunks.json.

    Returns passages grouped by parent section, each with an evidence ID,
    excerpt, parent context, and a source locator (file, line ranges, video
    link and timestamp). Status is "ok", "insufficient_evidence",
    "invalid_input", "index_mismatch" or "retrieval_unavailable".
    """
    if not isinstance(query, str) or not query.strip():
        return {"status": "invalid_input", "message": "Supply a non-empty query."}
    if type(top_k) is not int or not 1 <= top_k <= 10:
        return {"status": "invalid_input", "message": "Use a top_k of 1 to 10."}
    if content_types is not None and (
        not isinstance(content_types, list) or not content_types
        or any(t not in rag_index.CONTENT_TYPES for t in content_types)
    ):
        return {"status": "invalid_input",
                "message": f"content_types must be a non-empty list of {list(rag_index.CONTENT_TYPES)}."}
    if player_name is not None and (not isinstance(player_name, str) or not player_name.strip()):
        return {"status": "invalid_input", "message": "player_name must be a non-empty string."}
    if player_level is not None and player_level not in rag_index.LEVELS:
        return {"status": "invalid_input", "message": f"player_level must be one of {list(rag_index.LEVELS)}."}
    if available_equipment is not None and (
        not isinstance(available_equipment, list)
        or any(not isinstance(e, str) or not e.strip() for e in available_equipment)
    ):
        return {"status": "invalid_input", "message": "available_equipment must be a list of names."}

    try:
        index = load_rag_index(index_dir, chunks_path)
    except rag_index.IndexMismatch as exc:
        return {"status": "index_mismatch", "reasons": exc.reasons}
    except (OSError, ValueError) as exc:
        return {"status": "retrieval_unavailable", "message": f"The index could not be loaded: {exc}"}

    try:
        return index.search(query.strip(), content_types, player_name, player_level,
                            available_equipment, top_k)
    except rag_index.IndexMismatch as exc:
        return {"status": "index_mismatch", "reasons": exc.reasons}
    except Exception as exc:  # network or API failure while embedding the query
        return {"status": "retrieval_unavailable",
                "message": f"Query embedding failed ({type(exc).__name__})."}


# --------------------------------------------------------------------------
# validate_response
# --------------------------------------------------------------------------
import re as _re

import baseball_tool_schemas as _schemas

_NUMBER_RE = _re.compile(r"(?<![\w.])(-?\d+(?:\.\d+)?)(?:st|nd|rd|th)?(?!\w)")
_STEP_PREFIX_RE = _re.compile(r"^\s*\d+[.)]\s+")
_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "seventy": 70, "hundred": 100,
}
_JSON_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def _schema_errors(value, schema, path="$"):
    """Check the JSON-schema subset used by answer_schema."""
    errors = []
    types = schema.get("type")
    if types:
        types = types if isinstance(types, list) else [types]
        if not any(isinstance(value, _JSON_TYPES[t]) and not (t != "boolean" and isinstance(value, bool))
                   for t in types):
            return [f"{path}: expected {' or '.join(types)}"]
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: must be one of {schema['enum']}")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        errors += [f"{path}.{k}: missing" for k in schema.get("required", []) if k not in value]
        if schema.get("additionalProperties") is False:
            errors += [f"{path}.{k}: not allowed" for k in value if k not in props]
        for key, sub in props.items():
            if key in value:
                errors += _schema_errors(value[key], sub, f"{path}.{key}")
    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            errors += _schema_errors(item, schema["items"], f"{path}[{i}]")
    return errors


def _numbers_in(text):
    found = [(m.group(1), float(m.group(1))) for m in _NUMBER_RE.finditer(text)]
    lowered = text.lower()
    found += [(word, float(n)) for word, n in _NUMBER_WORDS.items() if _re.search(rf"\b{word}\b", lowered)]
    return found


def _number_supported(raw, value, evidence_values):
    decimals = len(raw.split(".")[1]) if "." in raw else 0
    for v in evidence_values:
        for candidate in (v, v * 100):  # 0.0485 may be written as 4.85%
            if abs(round(candidate, decimals) - value) < 1e-9 or abs(candidate - value) < 1e-9:
                return True
    return False


def _same_drill(a, b):
    a, b = _name_tokens(a) - {"drill", "the"}, _name_tokens(b) - {"drill", "the"}
    return bool(a) and bool(b) and (a <= b or b <= a)


def validate_response(draft_answer, evidence_ids, available_equipment=None, *,
                      evidence_store=None, judge=None):
    """Check a draft answer's structure, citations, numbers, drills and support.

    evidence_store maps each evidence ID from this request to what the tool
    returned: {"kind": "passage"|"stats", "text": str, "drills": [...]|None,
    "urls": [...]}. judge, if given, is called with the claims and their cited
    evidence texts and returns one verdict per item (see agent.py).
    """
    if not isinstance(draft_answer, dict):
        return {"status": "invalid_input", "message": "draft_answer must be an object."}
    if not isinstance(evidence_ids, list) or any(not isinstance(e, str) or not e for e in evidence_ids):
        return {"status": "invalid_input", "message": "evidence_ids must be a list of IDs."}
    if available_equipment is not None and (
        not isinstance(available_equipment, list) or any(not isinstance(e, str) for e in available_equipment)
    ):
        return {"status": "invalid_input", "message": "available_equipment must be a list of names."}

    store = evidence_store or {}
    known = set(evidence_ids)
    issues = []

    def issue(code, severity, path, detail, text=None, ids=None):
        issues.append({"code": code, "severity": severity, "path": path, "detail": detail,
                       "claim": text, "evidence_ids": ids or []})

    # 1. Structure
    structure = _schema_errors(draft_answer, _schemas.answer_schema)
    for error in structure:
        issue("invalid_structure", "error", error.split(":")[0], error)
    if structure:
        return {"status": "issues_found", "valid": False, "issues": issues,
                "checked": {"claims": 0, "drills": 0, "judge": "skipped"}}

    kind = draft_answer["answer_type"]
    claims, drills = draft_answer["claims"], draft_answer["drills"]
    if not draft_answer["summary"].strip():
        issue("invalid_structure", "error", "$.summary", "summary is empty")
    if kind == "answer" and not claims and not drills:
        issue("invalid_structure", "error", "$", "an answer needs at least one claim or drill")
    if kind == "clarifying_question" and not (draft_answer["follow_up"] or "").strip():
        issue("invalid_structure", "error", "$.follow_up", "a clarifying_question needs follow_up")

    # 2. Citations, numbers
    items = [(f"$.claims[{i}]", c["text"], c["evidence_ids"], [c["text"]]) for i, c in enumerate(claims)]
    items += [(f"$.drills[{i}]", d["name"], d["evidence_ids"],
               [d["name"], *[_STEP_PREFIX_RE.sub("", s) for s in d["steps"]], *d["safety_notes"]])
              for i, d in enumerate(drills)]
    for path, label, ids, texts in items:
        if not label.strip():
            issue("invalid_structure", "error", path, "text or name is empty")
        if not ids:
            if kind == "answer":
                issue("missing_citation", "error", path, "no evidence ID", label)
            continue
        for eid in ids:
            if eid not in known:
                issue("unknown_citation", "error", path, f"{eid} was not returned by a tool in this request",
                      label, [eid])
            elif store and eid not in store:
                issue("unverifiable_citation", "warning", path, f"no stored content for {eid}", label, [eid])
        cited = [store[e] for e in ids if e in store]
        if cited:
            evidence_values = [v for e in cited for _, v in _numbers_in(e["text"])]
            for text in texts:
                for raw, value in _numbers_in(text):
                    if raw.isalpha():
                        continue  # number words in the draft are not checked
                    if not _number_supported(raw, value, evidence_values):
                        issue("numerical_mismatch", "error", path,
                              f"{raw} does not appear in the cited evidence", text, ids)

    # The summary may only restate claims, so its numbers must appear somewhere cited.
    all_cited = [store[e] for _, _, ids, _ in items for e in ids if e in store]
    if all_cited:
        values = [v for e in all_cited for _, v in _numbers_in(e["text"])]
        for raw, value in _numbers_in(draft_answer["summary"]):
            if not raw.isalpha() and not _number_supported(raw, value, values):
                issue("numerical_mismatch", "error", "$.summary",
                      f"{raw} does not appear in any cited evidence", draft_answer["summary"])

    # 3. Drills: equipment, safety notes, video link
    have = rag_index.normalize_equipment(available_equipment) if available_equipment is not None else None
    for i, drill in enumerate(drills):
        path = f"$.drills[{i}]"
        cited = [store[e] for e in drill["evidence_ids"] if e in store]
        source_drills = [d for e in cited for d in (e.get("drills") or []) if _same_drill(d["name"], drill["name"])]
        needed = rag_index.normalize_equipment(drill["equipment"])
        for d in source_drills:
            needed |= rag_index.normalize_equipment(d.get("equipment") or [])
        if have is not None and needed - have:
            issue("unavailable_equipment", "error", path,
                  f"needs {sorted(needed - have)}, which the hitter did not list", drill["name"],
                  drill["evidence_ids"])
        source_notes = [n for d in source_drills for n in (d.get("safety_notes") or [])]
        if source_notes and not drill["safety_notes"]:
            issue("missing_safety_notes", "error", path,
                  f"the source gives safety notes: {source_notes}", drill["name"], drill["evidence_ids"])
        if drill["video_url"]:
            urls = {u for e in cited for u in e.get("urls") or []}
            if drill["video_url"] not in urls:
                issue("unsupported_link", "error", path,
                      "video_url is not a link from this drill's cited evidence", drill["name"],
                      drill["evidence_ids"])

    # 4. Meaning: does each item say what its evidence says?
    judge_state = "skipped"
    if judge and store and kind == "answer":
        to_judge = []
        for path, label, ids, texts in items:
            cited = [{"id": e, "text": store[e]["text"]} for e in ids if e in store]
            if cited:
                to_judge.append({"path": path, "text": "\n".join(texts), "evidence": cited})
        if to_judge:
            try:
                verdicts = judge(to_judge)
                judge_state = "ran"
                for item, verdict in zip(to_judge, verdicts):
                    if verdict.get("verdict") == "not_supported":
                        issue("unsupported_claim", "error", item["path"], verdict.get("reason", ""),
                              item["text"], [e["id"] for e in item["evidence"]])
                    elif verdict.get("verdict") == "partially_supported":
                        issue("partially_supported_claim", "warning", item["path"], verdict.get("reason", ""),
                              item["text"], [e["id"] for e in item["evidence"]])
            except Exception as exc:  # the judge is optional; report and continue
                judge_state = "failed"
                issue("judge_unavailable", "warning", "$", f"semantic check failed ({type(exc).__name__})")

    errors = [i for i in issues if i["severity"] == "error"]
    return {
        "status": "issues_found" if issues else "valid",
        "valid": not errors,
        "issues": issues,
        "checked": {"claims": len(claims), "drills": len(drills), "judge": judge_state},
    }
