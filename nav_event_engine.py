from enum import Enum
from typing import Dict
from config import Config


class NavState(str, Enum):
    CRUISE = "CRUISE"
    AVOID = "AVOID"
    STOP = "STOP"


class NavEventEngine:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.state = NavState.CRUISE
        self.reason = "초기화 완료"

    def step(self, perception: Dict, fc_state: Dict) -> Dict:
        min_front = perception.get("min_front_dist", 9.9)
        min_left = perception.get("min_left_dist", 9.9)
        min_right = perception.get("min_right_dist", 9.9)

        # 배터리 저전압 등 FC 상태 이벤트도 함께 체크 가능
        batt_v = fc_state.get("battery_v", 11.1)
        if batt_v > 0 and batt_v < 10.2:
            self.state = NavState.STOP
            self.reason = f"배터리 전압 주의 ({batt_v:.2f}V)"
            return self._cmd(0.0, 0.0, 0.0)

        # 1순위 이벤트: 긴급 정지 임계값 이내 진입
        if min_front <= self.cfg.stop_distance:
            self.state = NavState.STOP
            self.reason = f"전방 근접 정지 ({min_front:.2f}m <= {self.cfg.stop_distance:.2f}m)"
            return self._cmd(0.0, 0.0, 0.0)

        # 2순위 이벤트: 안전 이격 거리 이내 장애물 감지 -> 여유 큰 쪽으로 회피
        if min_front <= self.cfg.safe_distance:
            self.state = NavState.AVOID
            if min_left >= min_right:
                self.reason = f"전방 장애물({min_front:.2f}m) -> 좌측 회피"
                return self._cmd(self.cfg.avoid_speed_fwd, self.cfg.avoid_speed_lat, 0.0)
            else:
                self.reason = f"전방 장애물({min_front:.2f}m) -> 우측 회피"
                return self._cmd(self.cfg.avoid_speed_fwd, -self.cfg.avoid_speed_lat, 0.0)

        # 3순위: 이벤트 없음 -> 사용자 조건 기반 경로 진행
        self.state = NavState.CRUISE
        self.reason = f"조건 주행 중 (목표 방위 {self.cfg.target_heading_deg:.0f}°, 전방 {min_front:.2f}m)"
        return self._cmd(self.cfg.cruise_speed, 0.0, 0.0)

    def _cmd(self, vx: float, vy: float, yaw_rate: float) -> Dict:
        return {
            "state": self.state.value,
            "reason": self.reason,
            "vx": round(vx, 3),
            "vy": round(vy, 3),
            "yaw_rate": round(yaw_rate, 3),
        }
