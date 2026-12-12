import math
import time
from typing import Dict, List, Tuple


class LidarDetector:
    def __init__(self, port: str, baud: int, use_mock: bool = True):
        self.port = port
        self.baud = baud
        self.use_mock = use_mock
        self.serial = None
        self.x = 0.0
        self.y = 0.0
        self.yaw_deg = 0.0
        self._last_time = time.monotonic()
        self._mock_phase = 0.0

        if not self.use_mock:
            import serial
            self.serial = serial.Serial(self.port, self.baud, timeout=0.1)

    def _get_raw_points(self) -> List[Tuple[float, float]]:
        """
        반환 형식: [(angle_deg, distance_m), ...]
        angle_deg: 0도가 정면, 양수(+)가 반시계(좌측), 음수(-)가 시계(우측) 기준
        """
        if self.use_mock:
            self._mock_phase += 0.12
            points: List[Tuple[float, float]] = []
            # 사방 벽(약 3.5m) + 주기적으로 전방에 다가오는 장애물 시뮬레이션
            obs_dist = 1.8 - 1.5 * abs(math.sin(self._mock_phase * 0.4))
            for deg in range(-180, 180, 5):
                dist = 3.5
                if -20 <= deg <= 20:
                    dist = min(dist, obs_dist)
                points.append((float(deg), dist))
            return points

        # 실제 시리얼 스트림 파싱 위치 (보유 LiDAR 프레임 프로토콜에 맞게 구현)
        if self.serial and self.serial.in_waiting > 0:
            _ = self.serial.readline()
        return []

    def update(self) -> Dict:
        now = time.monotonic()
        dt = max(1e-3, now - self._last_time)
        self._last_time = now

        raw_points = self._get_raw_points()

        # 1. 유효 거리 필터링 (0.08m ~ 12.0m)
        valid_points = [
            (ang, dist) for ang, dist in raw_points if 0.08 <= dist <= 12.0
        ]

        # 2. 전방 / 좌측 / 우측 영역 최소 거리 계산
        front_dists = [d for a, d in valid_points if abs(a) <= 30.0]
        left_dists = [d for a, d in valid_points if 30.0 < a <= 90.0]
        right_dists = [d for a, d in valid_points if -90.0 <= a < -30.0]

        min_front = min(front_dists) if front_dists else 9.9
        min_left = min(left_dists) if left_dists else 9.9
        min_right = min(right_dists) if right_dists else 9.9

        # 3. 간단 위치(2D Odometry) 누적 예시
        # 실제 운용 시 스캔 매칭 또는 FC 속도 피드백으로 고도화 가능
        if min_front > 0.5:
            step_v = 0.25 if self.use_mock else 0.0
            rad = math.radians(self.yaw_deg)
            self.x += step_v * math.cos(rad) * dt
            self.y += step_v * math.sin(rad) * dt

        # 시각화 부하를 줄이기 위해 10도 간격 샘플 포인트 반환
        viz_points = [[a, round(d, 3)] for a, d in valid_points if int(a) % 10 == 0]

        return {
            "x": round(self.x, 3),
            "y": round(self.y, 3),
            "yaw_deg": round(self.yaw_deg, 1),
            "min_front_dist": round(min_front, 3),
            "min_left_dist": round(min_left, 3),
            "min_right_dist": round(min_right, 3),
            "points": viz_points,
        }

    def close(self):
        if self.serial and self.serial.is_open:
            self.serial.close()
