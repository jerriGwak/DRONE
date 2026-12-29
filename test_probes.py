import os
import re
import subprocess
import threading
import time
from typing import List, Optional, Tuple

from config import CFG
from telemetry import LidarState, MotorState, PowerState, Snapshot, now_ms

try:
    import serial  # type: ignore
except ImportError:
    serial = None


def read_throttled_hex() -> Optional[str]:
    try:
        out = subprocess.check_output(
            ["vcgencmd", "get_throttled"], text=True, stderr=subprocess.DEVNULL, timeout=1.0
        ).strip()
        m = re.search(r"0x[0-9a-fA-F]+", out)
        return m.group(0) if m else out
    except Exception:
        return None


def compute_sectors(points: List[Tuple[float, float]], fov_deg: float) -> dict:
    half = fov_deg / 2.0
    front, left, right = [], [], []
    for angle, dist in points:
        if dist <= 0.05 or dist > 30.0:
            continue
        # 0 deg = 정면, 음수 = 좌측, 양수 = 우측 기준 정규화
        a = ((angle + 180.0) % 360.0) - 180.0
        if -half <= a <= half:
            front.append(dist)
        elif -135.0 <= a < -half:
            left.append(dist)
        elif half < a <= 135.0:
            right.append(dist)
    return {
        "front": round(min(front), 3) if front else None,
        "left": round(min(left), 3) if left else None,
        "right": round(min(right), 3) if right else None,
    }


class HardwareMonitor:
    """실물 연결 상태를 감시한다. 장치가 없으면 임의 값을 만들지 않고 상태만 보고한다."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._lidar_frame_times: List[float] = []

        self.power = PowerState(source=CFG.power_source, min_pack_v=CFG.min_pack_volt)
        self.motor = MotorState(port=CFG.fc_port, dry_run=CFG.dry_run)
        self.lidar = LidarState(port=CFG.lidar_port)

    def start(self) -> None:
        threading.Thread(target=self._power_loop, daemon=True).start()
        threading.Thread(target=self._serial_probe_loop, daemon=True).start()

    def stop(self) -> None:
        self._stop.set()

    def _power_loop(self) -> None:
        while not self._stop.is_set():
            throttled = read_throttled_hex()
            undervolt = False
            if throttled:
                try:
                    val = int(throttled, 16)
                    # bit 0: 현재 저전압, bit 16: 과거 저전압 발생 이력
                    undervolt = bool(val & 0x1)
                except ValueError:
                    pass
            with self._lock:
                self.power.throttled_hex = throttled
                if throttled is None:
                    self.power.ok = None
                    self.power.note = "vcgencmd_unavailable"
                else:
                    self.power.ok = not undervolt
                    self.power.note = "undervolt_now" if undervolt else "rail_ok"
            time.sleep(1.0)

    def _serial_probe_loop(self) -> None:
        while not self._stop.is_set():
            t_mono = time.monotonic()
            t_epoch = now_ms()

            lidar_exists = os.path.exists(CFG.lidar_port)
            fc_exists = os.path.exists(CFG.fc_port)

            with self._lock:
                self.motor.ok = fc_exists and (serial is not None)
                self.motor.note = "port_ready_dry_run" if fc_exists else "fc_port_missing"
                if fc_exists and self.motor.last_hb_ms is not None:
                    self.motor.hb_age_ms = t_epoch - self.motor.last_hb_ms

                if not lidar_exists:
                    self.lidar.ok = False
                    self.lidar.alive = False
                    self.lidar.error = "lidar_port_missing"
                elif serial is None:
                    self.lidar.ok = False
                    self.lidar.alive = False
                    self.lidar.error = "pyserial_not_installed"
                else:
                    self.lidar.ok = True
                    self.lidar.error = "parser_pending_model_frame"
                    if self.lidar.last_seen_ms is not None:
                        age = t_epoch - self.lidar.last_seen_ms
                        self.lidar.age_ms = age
                        self.lidar.alive = age <= CFG.lidar_stale_ms

                # 신선도 만료 시 이전 포인트/HZ 정리
                if not self.lidar.alive:
                    self.lidar.hz = 0.0
                    self.lidar.points = []
                    self.lidar.point_count = 0

            # 실제 LiDAR 모델 프레임 파서가 붙으면 여기서 push_lidar_scan(points) 호출
            _ = t_mono
            time.sleep(0.2)

    def push_lidar_scan(self, points: List[Tuple[float, float]]) -> None:
        """실측 파서가 완성된 1회전 스캔을 넘길 때 호출."""
        now_m = time.monotonic()
        now_e = now_ms()
        with self._lock:
            self._lidar_frame_times.append(now_m)
            self._lidar_frame_times = [t for t in self._lidar_frame_times if now_m - t <= 2.0]
            hz = len(self._lidar_frame_times) / 2.0 if len(self._lidar_frame_times) >= 2 else 0.0

            self.lidar.ok = True
            self.lidar.alive = True
            self.lidar.last_seen_ms = now_e
            self.lidar.age_ms = 0
            self.lidar.hz = round(hz, 1)
            self.lidar.points = points
            self.lidar.point_count = len(points)
            self.lidar.sectors_m = compute_sectors(points, CFG.front_fov_deg)
            self.lidar.error = ""

    def snapshot(self) -> Snapshot:
        with self._lock:
            return Snapshot(
                ts_ms=now_ms(),
                tailscale_bind=f"{CFG.bind_host}:{CFG.bind_port}",
                power=PowerState(**self.power.__dict__),
                motor=MotorState(**self.motor.__dict__),
                lidar=LidarState(
                    port=self.lidar.port,
                    ok=self.lidar.ok,
                    alive=self.lidar.alive,
                    hz=self.lidar.hz,
                    last_seen_ms=self.lidar.last_seen_ms,
                    age_ms=self.lidar.age_ms,
                    point_count=self.lidar.point_count,
                    sectors_m=dict(self.lidar.sectors_m),
                    points=list(self.lidar.points),
                    error=self.lidar.error,
                ),
            )
