"""Central configuration: paths, data sources, and the FPL 2025/26 scoring rules.

Scoring constants live here (not hard-coded across modules) so a rules change —
like the 2025/26 defensive-contribution addition — is a one-line edit.
"""

from __future__ import annotations

import os
from pathlib import Path

# --------------------------------------------------------------------------- #
# Paths (override the data root with FPLEDGE_DATA_DIR)
# --------------------------------------------------------------------------- #
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("FPLEDGE_DATA_DIR", ROOT / "data"))
RAW_DIR = DATA_DIR / "raw"            # immutable, timestamped landing zone

# Where the raw zone actually lives. Empty (the default) means local disk under RAW_DIR; set to
# an `s3://bucket/prefix` URI and `ingest.landing` writes there instead, with callers unchanged.
# This is what lets the captures run on a scheduler in the cloud rather than one laptop — the
# data they collect cannot be back-filled at any price, so a single copy on a single machine is
# the risk, not the cost.
RAW_URI = os.environ.get("FPLEDGE_RAW_URI", "")

# Where the SERVING artifacts live — the JSON the API reads. Separate from RAW_URI on purpose:
# the raw zone is immutable and partitioned by ingest time, serving artifacts are overwritten
# every precompute and addressed by a flat name. They can point at the same bucket, but they are
# not the same kind of thing and conflating them would give one set of guarantees to both.
SERVING_URI = os.environ.get("FPLEDGE_SERVING_URI", "")
PROCESSED_DIR = DATA_DIR / "processed"
DUCKDB_PATH = DATA_DIR / "fpledge.duckdb"

# --------------------------------------------------------------------------- #
# Data sources
# --------------------------------------------------------------------------- #
FPL_API_BASE = "https://fantasy.premierleague.com/api"
SEASON = "2026-27"  # the live FPL API serves the current game; update each season

# Polite scraping/API defaults (the FPL API is unauthenticated but undocumented;
# be a good citizen so you don't get rate-limited mid-season).
HTTP_TIMEOUT = 20
HTTP_USER_AGENT = "fpledge/0.1 (personal research project)"
FPL_API_MIN_INTERVAL_S = 0.7   # min seconds between element-summary calls

# --------------------------------------------------------------------------- #
# FPL position codes (FPL element_type)
# --------------------------------------------------------------------------- #
ELEMENT_TYPE_TO_POS = {1: "GK", 2: "DEF", 3: "MID", 4: "FWD"}
POSITIONS = ("GK", "DEF", "MID", "FWD")

# --------------------------------------------------------------------------- #
# FPL scoring — 2025/26
# --------------------------------------------------------------------------- #
APPEARANCE_60_POINTS = 2       # played 60+ minutes
APPEARANCE_SUB_POINTS = 1      # played 1–59 minutes
GOAL_POINTS = {"GK": 6, "DEF": 6, "MID": 5, "FWD": 4}
ASSIST_POINTS = 3
CLEAN_SHEET_POINTS = {"GK": 4, "DEF": 4, "MID": 1, "FWD": 0}  # only if 60+ mins
GOALS_CONCEDED_PER_PENALTY = 2  # -1 per 2 conceded (GK/DEF only)
SAVES_PER_POINT = 3             # +1 per 3 saves (GK)
# Expected saves per goal the opponent is expected to score (x_saves = this x opponent lambda).
# Measured on 2023-24 to 2025-26, 9,428 keeper fixtures, and confirmed held out on 2022-23
# (HANDOFF §41). It was 3.0, never measured, which projected every keeper about 0.8 save
# points a game too high.
SAVES_PER_EXPECTED_GOAL = 2.02
PENALTY_SAVE_POINTS = 5
PENALTY_MISS_POINTS = -2
YELLOW_CARD_POINTS = -1
RED_CARD_POINTS = -3
OWN_GOAL_POINTS = -2

# Defensive Contribution (capped at +DC_POINTS per match). Introduced 2025/26;
# thresholds UNCHANGED for 2026/27 (only a BPS tweak that season: 1 BPS per 3 CBI).
# Defenders:            10+ CBIT  (clearances + blocks + interceptions + tackles)
# Midfielders/Forwards: 12+ CBIRT (CBIT + ball recoveries)
# Source: premierleague.com / fantasyfootballscout.co.uk (verify each season).
DC_POINTS = 2
DC_THRESHOLD_DEF = 10
DC_THRESHOLD_MID_FWD = 12

# Minutes in a 1-59 minute appearance, mostly off the bench: 22.2 on average for outfield players
# in 2025-26. Splits a minutes prediction into "plays 60+" and "comes on" (HANDOFF §42).
SUB_APPEARANCE_MINUTES = 22.0
# Negative-binomial size of a match's defensive-action count (variance = mean + mean^2/size),
# fitted on 2025-26 full games. Held out on 2026-27 with the case split: SHIP (HANDOFF §42).
DC_NB_SIZE = {"DEF": 20, "MID": 39, "FWD": 39}

# Cards (docs/MODEL_FIXES.md E3): yellows and reds per 90 by position, from the previous season's
# regulars (270+ minutes). Every player of a position gets his position's rate: the test chose it
# over any blend with a player's own record, which is only weakly his. Refresh each summer from the
# season just finished (`eval.cards_assists.card_prior`). These are 2025-26's.
CARD_RATES_PER90 = {"GK": (0.0729, 0.0013), "DEF": (0.1814, 0.0083),
                    "MID": (0.1871, 0.0048), "FWD": (0.1467, 0.0)}
# Assist factor by position (E4): FPL assists / projected assists over 2023-26. FPL credits assists
# xA cannot see (a won penalty, a parried shot scored from), most of them to forwards.
ASSIST_SCALE = {"DEF": 0.78, "MID": 0.84, "FWD": 1.32}
# Cards and assists went live on the owner's decision after an inconclusive held-out test (HANDOFF
# §43); `scripts/compare_cards_assists.py --confirm` on 2026-27 GW11-18 decides whether they stay.

# Score outlook (boom/bust, third rule; docs/BOOM_BUST.md). The precompute stores, per expected
# starter, his likely range (10th-90th percentile of his gameweek points) and, where that label
# passed development, "high ceiling". STORED ONLY: the API does not pass it on and nothing
# displays it until `scripts/compare_boom_bust.py --confirm3` (after 2026-27 GW18) says what ships.
# Then trim these to what shipped. False turns the computation off.
OUTLOOK_COMPUTE = True
OUTLOOK_MIN_P_PLAY = 0.5                              # the tested population: expected starters
OUTLOOK_RANGE_POSITIONS = ("GK", "DEF", "MID", "FWD")  # passed development (HANDOFF §50)
OUTLOOK_CEILING_POSITIONS = ("MID", "FWD")            # passed development; not defenders

# --------------------------------------------------------------------------- #
# Match engine defaults
# --------------------------------------------------------------------------- #
MAX_GOALS = 10          # scoreline matrix is (MAX_GOALS+1) x (MAX_GOALS+1)
DIXON_COLES_RHO = -0.03  # low-score dependence; refit from data, this is a prior
