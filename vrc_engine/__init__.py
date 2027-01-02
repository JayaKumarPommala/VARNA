"""VRC Engine — Vedic Recitation and Chandas over immutable VARṆA RC2."""
from .recitation import (METHODS, MAX_GROUPS, MAX_POSITIONS, SHORT, METRES,
    Plan, schedule, word_spans, plan_frame, packed_word, verify_order)
from .chandas import Syllable, scan_pada, assess_metre
from .accents import Accent, accent_inventory, compare_accents, compare_bundles
from .sandhi import Join, project_join, project_sakala_ekibhava
from .variants import Event, WitnessPlan, witness_plan, verify_events
from .engine import Boundary, audit_schedule
from .sandhi import compare_join_witness
from .diagnostics import LOGGER, JSONFormatter
from .integrity import FrameReceipt, IntegrityError, seal_frame, verify_frame
from .srutisvara import (NAME as SRUTISVARA_NAME, Articulation, Segment,
                        SurfaceEvent, Realization, articulation, realize, realize_bundle)
from .calibration import Observation, compare_aligned
