from dataclasses import dataclass


@dataclass
class Config:
    # 시리얼 및 통신 설정
    lidar_port: str = "/dev/ttyUSB0"
    lidar_baud: int = 115200
    fc_port: str = "/dev/ttyAMA0"
    fc_baud: int = 921600

    # Tailscale 웹소켓/HTTP 서버 설정
    viz_host: str = "0.0.0.0"
    viz_port: int = 8000
    viz_fps: float = 10.0

    # 제어 루프 주기 (Hz)
    loop_hz: float = 20.0

    # 사용자 주행 조건 및 이벤트 거리 기준 (단위: m, deg)
    cruise_speed: float = 0.4
    avoid_speed_fwd: float = 0.15
    avoid_speed_lat: float = 0.35
    target_heading_deg: float = 0.0
    safe_distance: float = 1.2
    stop_distance: float = 0.5
    front_fov_deg: float = 30.0  # 전방 ±30도(총 60도)를 전방 감시 영역으로 취급

    # 하드웨어 미연결 시 지상 로직 검증용 Mock 모드
    use_mock_lidar: bool = True
    use_mock_fc: bool = True


CFG = Config()
