get_player_metrics = {
    "name": "get_player_metrics",
    "description": (
        "Look up a named MLB batter in the Baseball Savant CSV. Return Hard-Hit%, "
        "Barrel% per batted-ball event, Adjusted EV in mph, K%, LA Sweet-Spot%, "
        "Whiff%, home runs, home runs per plate appearance, and plate appearances. "
        "Include the player ID, season, export provenance, evidence ID, and "
        "same-season cohort benchmarks (rank, percentile, quartile band, and cohort "
        "median) for available metrics. Use home runs and HR per PA to check a "
        "question's premise before interpreting contact quality. Use null for "
        "missing values. Report an ambiguous match with candidates. Report a "
        "plate-appearance shortfall only when verified."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "player_name": {
                "type": "string",
                "minLength": 1,
                "description": "The player's name, such as 'Shohei Ohtani' or 'Jung Hoo Lee'.",
            },
            "player_id": {
                "type": "integer",
                "minimum": 1,
                "description": "Verified MLB player ID to disambiguate the supplied name.",
            },
            "season": {
                "type": "integer",
                "minimum": 2015,
                "default": 2026,
                "description": "Statcast season to look up. Omit for the 2026 project export.",
            },
        },
        "required": ["player_name"],
        "additionalProperties": False,
    },
}

find_reference_player = {
    "name": "find_reference_player",
    "description": (
        "Rank eligible MLB batters by a batting style or a single metric using the "
        "Baseball Savant CSV. For fewer swings overall, rank Swing% ascending. "
        "For fewer swings at pitches outside the zone, rank Chase% ascending. "
        "For fewer misses per swing, rank Whiff% ascending. Use contact for frequent "
        "contact, or contact_low_swing for frequent contact with fewer swings. "
        "Clarify ambiguous goals before calling. "
        "Return rank, player ID and name, plate appearances, ranking value, "
        "supporting metrics, cohort benchmarks, export provenance, and an evidence ID. "
        "For Swing% and Chase% rankings, include Swing%, Chase%, and Zone Swing% "
        "when available. For contact rankings, include K%, Whiff%, Contact% "
        "(100 minus Whiff%), Swing%, and Hard-Hit% when available. Return "
        "metric_unavailable if the export lacks a required ranking column. For a "
        "named batter's approach or swing mechanics, call RAG_Retrieval."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "criteria": {
                "type": "object",
                "description": "Choose either a batting style or a single metric.",
                "oneOf": [
                    {
                        "properties": {
                            "style": {
                                "type": "string",
                                "enum": ["power", "contact", "contact_low_swing", "mid_range"],
                                "description": (
                                    "Power averages percentiles for barrel_batted_rate, "
                                    "hard_hit_percent, and avg_hyper_speed (Adjusted EV). "
                                    "Contact favors low k_percent and whiff_percent equally. "
                                    "Contact_low_swing orders the top ten contact hitters by "
                                    "lowest swing_percent. Mid-range ranks higher "
                                    "sweet_spot_percent first as a launch-angle proxy."
                                ),
                            },
                        },
                        "required": ["style"],
                        "additionalProperties": False,
                    },
                    {
                        "properties": {
                            "metric": {
                                "type": "string",
                                "enum": [
                                    "hard_hit_percent",
                                    "barrel_percent",
                                    "adjusted_exit_velocity_mph",
                                    "strikeout_percent",
                                    "launch_angle_sweet_spot_percent",
                                    "whiff_percent",
                                    "swing_percent",
                                    "chase_percent",
                                ],
                                "description": (
                                    "Metric to sort by across eligible batters. Swing% uses all pitches. "
                                    "Chase% uses pitches outside the strike zone. Whiff% uses swings."
                                ),
                            },
                            "direction": {
                                "type": "string",
                                "enum": ["asc", "desc"],
                                "default": "desc",
                                "description": "Use 'asc' for lowest values and 'desc' for highest.",
                            },
                        },
                        "required": ["metric"],
                        "additionalProperties": False,
                    },
                ],
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 10,
                "default": 10,
                "description": "Maximum number of batters to return. Omit for up to ten.",
            },
        },
        "required": ["criteria"],
        "additionalProperties": False,
    },
}

rag_retrieval = {
    "name": "RAG_Retrieval",
    "description": (
        "Retrieve passages from the reviewed baseball hitting index for mechanics, "
        "explanations, player breakdowns, examples, or drills. Return excerpts, "
        "source titles and links, page or video timestamp where available, evidence IDs, "
        "and equipment requirements for drills. Report insufficient evidence when "
        "the index cannot support the requested coaching or player-specific claim."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "minLength": 1,
                "description": "A focused batting question or skill to search for.",
            },
            "content_types": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": ["mechanics", "player_breakdown", "example", "drill"],
                },
                "minItems": 1,
                "uniqueItems": True,
                "description": "Restrict to any of these content types. Omit to search all types.",
            },
            "player_name": {
                "type": "string",
                "minLength": 1,
                "description": "Require this player in the source metadata for a named-player breakdown.",
            },
            "player_level": {
                "type": "string",
                "enum": ["youth", "high_school", "adult_amateur"],
                "description": "Hitter's playing level, when known.",
            },
            "available_equipment": {
                "type": "array",
                "items": {"type": "string", "minLength": 1},
                "uniqueItems": True,
                "description": (
                    "Equipment available for drills, such as bat, baseballs, tee, and net. "
                    "Omit if unknown. An empty list means no equipment is available."
                ),
            },
            "top_k": {
                "type": "integer",
                "minimum": 1,
                "maximum": 10,
                "default": 8,
                "description": "Maximum number of passages to return. Omit for up to eight.",
            },
        },
        "required": ["query"],
        "additionalProperties": False,
    },
}

validate_response = {
    "name": "validate_response",
    "description": (
        "Check a draft batting answer against the application's answer schema and "
        "the trusted evidence retrieved for the current request. Return issue codes "
        "and affected claims for invalid structure, missing citations, unsupported "
        "claims, numerical mismatches, or drills requiring unavailable equipment."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "draft_answer": {
                "type": "object",
                "description": "Draft response payload in answer_schema, with evidence IDs on source-dependent claims.",
            },
            "evidence_ids": {
                "type": "array",
                "items": {"type": "string", "minLength": 1},
                "uniqueItems": True,
                "description": "IDs returned by retrieval and stats tools for this request. May be empty.",
            },
            "available_equipment": {
                "type": "array",
                "items": {"type": "string", "minLength": 1},
                "uniqueItems": True,
                "description": "Known equipment available to the hitter. Omit if unknown.",
            },
        },
        "required": ["draft_answer", "evidence_ids"],
        "additionalProperties": False,
    },
}

get_bat_tracking_metrics = {
    "name": "get_bat_tracking_metrics",
    "description": (
        "Look up measured MLB swing traits for one batter and season in Statcast "
        "Bat Tracking and Swing Path data. Return available average bat speed, swing "
        "length, attack angle, and swing path tilt with units, sample counts where "
        "available, source links, and an evidence ID. Report missing tracking coverage explicitly."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "player_name": {
                "type": "string",
                "minLength": 1,
                "description": "The MLB batter whose measured swing traits are requested.",
            },
            "player_id": {
                "type": "integer",
                "minimum": 1,
                "description": "Verified MLB player ID to disambiguate the supplied name.",
            },
            "season": {
                "type": "integer",
                "minimum": 2023,
                "default": 2026,
                "description": "Bat-tracking season to look up. Omit for the project season, 2026.",
            },
        },
        "required": ["player_name"],
        "additionalProperties": False,
    },
}

# --------------------------------------------------------------------------
# Application answer schema
# --------------------------------------------------------------------------
# The agent's final answer is a JSON object in this shape. validate_response
# checks drafts against it, and app.py renders it as markdown. The schema is
# kept within OpenAI strict-mode limits (every property required, no
# additionalProperties, nullable via a "null" type); non-empty text is
# enforced by validate_response instead of minLength.
_EVIDENCE_IDS = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Evidence IDs returned by tools in this request that support this item.",
}

answer_schema = {
    "type": "object",
    "properties": {
        "answer_type": {
            "type": "string",
            "enum": ["answer", "clarifying_question", "insufficient_evidence", "refusal"],
            "description": (
                "answer: grounded coaching or stats answer. clarifying_question: you need one "
                "detail before searching. insufficient_evidence: the tools do not cover it. "
                "refusal: off-topic or unsafe request."
            ),
        },
        "summary": {
            "type": "string",
            "description": "One or two plain sentences that lead the answer. No facts that are not also in claims.",
        },
        "claims": {
            "type": "array",
            "description": "Each factual or coaching statement, one idea per item, with its evidence IDs.",
            "items": {
                "type": "object",
                "properties": {"text": {"type": "string"}, "evidence_ids": _EVIDENCE_IDS},
                "required": ["text", "evidence_ids"],
                "additionalProperties": False,
            },
        },
        "drills": {
            "type": "array",
            "description": "Drills recommended, taken from retrieved passages.",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "steps": {"type": "array", "items": {"type": "string"}},
                    "equipment": {"type": "array", "items": {"type": "string"}},
                    "safety_notes": {"type": "array", "items": {"type": "string"}},
                    "video_url": {
                        "type": ["string", "null"],
                        "description": "url_at_time from the same result as this drill, or null.",
                    },
                    "evidence_ids": _EVIDENCE_IDS,
                },
                "required": ["name", "steps", "equipment", "safety_notes", "video_url", "evidence_ids"],
                "additionalProperties": False,
            },
        },
        "follow_up": {
            "type": ["string", "null"],
            "description": "A question back to the user (required for clarifying_question), or null.",
        },
    },
    "required": ["answer_type", "summary", "claims", "drills", "follow_up"],
    "additionalProperties": False,
}

submit_answer = {
    "name": "submit_answer",
    "description": (
        "Submit your final answer as JSON in the application's answer schema. It is "
        "validated against the evidence from this request; if issues come back, fix "
        "them and submit again."
    ),
    "input_schema": answer_schema,
}
