from dataclasses import dataclass, field, asdict
import time
from typing import List, Optional, Tuple


def now_ms() -> int:
    return int(time.monotonic() * 1000)


@dataclass
class PowerState:
    source: str
    batt_v: Optional[float] = None
    min_pack_v: float = 14.0
    throttled_hex: Optional[str] = None
    ok: Optional[bool] = None
    note: str = "pending_hardware"


@dataclass
class MotorState:
    port: str
    dry_run: bool = True
    armed: bool = False
    mode: str = "UNKNOWN"
    last_hb_ms: Optional[int] = None
    hb_age_ms: Optional[int] = None
    ok: bool = False
    note: str = "locked_dry_run"


@dataclass
class LidarState:
    port: str
    ok: bool = False
    alive: bool = False
    hz: float = 0.0
    last_seen_ms: Optional[int] = None
    age_ms: Optional[int] = None
    point_count: int = 0
    sectors_m: dict = field(default_factory=lambda: {"front": None, "left": None, "right": None})
    # [[angle_deg, range_m], ...] 원본 그대로 전달
    points: List[Tuple[float, float]] = field(default_factory=list)
    error: str = ""


@dataclass
class Snapshot:
    ts_ms: int
    tailscale_bind: str
    power: PowerState
    motor: MotorState
    lidar: LidarState

    def to_dict(self) -> dict:
        return asdict(self)
