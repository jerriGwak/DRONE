from dataclasses import dataclass

from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    # 네트워크 / Tailscale 바인딩 (0.0.0.0이면 Tailscale IP로 접속 가능)
    bind_host: str = "0.0.0.0"
    bind_port: int = 8080
    stream_hz: float = 10.0

    # 전원 기준 (4S 기본, 실제 셀 수에 맞게 변경)
    battery_cells: int = 4
    min_cell_volt: float = 3.5
    power_source: str = "ubec_5v_5a_usb_c"

    # 시리얼 포트 (/dev/serial/by-id/ 권장)
    lidar_port: str = "/dev/serial/by-id/usb-lidar-if00-port0"
    lidar_baud: int = 115200
    fc_port: str = "/dev/serial/by-id/usb-fc-if00-port0"
    fc_baud: int = 115200

    # 센서 신선도(stale) 임계치
    lidar_stale_ms: int = 500
    fc_stale_ms: int = 1000

    # 시각화 기준선 (판정용이 아니라 화면 오버레이용)
    front_fov_deg: float = 60.0
    stop_dist_m: float = 0.8
    avoid_dist_m: float = 1.6
    max_plot_range_m: float = 5.0

    # 안전 잠금 (1단계 모터 테스트 전까지 True 유지)
    dry_run: bool = True

    @property
    def min_pack_volt(self) -> float:
        return round(self.battery_cells * self.min_cell_volt, 2)


CFG = Config()

# @dataclass
# class Config:
#     # 시리얼 및 통신 설정
#     lidar_port: str = "/dev/ttyUSB0"
#     lidar_baud: int = 115200
#     fc_port: str = "/dev/ttyAMA0"
#     fc_baud: int = 921600

#     # Tailscale 웹소켓/HTTP 서버 설정
#     viz_host: str = "0.0.0.0"
#     viz_port: int = 8000
#     viz_fps: float = 10.0

#     # 제어 루프 주기 (Hz)
#     loop_hz: float = 20.0

#     # 사용자 주행 조건 및 이벤트 거리 기준 (단위: m, deg)
#     cruise_speed: float = 0.4
#     avoid_speed_fwd: float = 0.15
#     avoid_speed_lat: float = 0.35
#     target_heading_deg: float = 0.0
#     safe_distance: float = 1.2
#     stop_distance: float = 0.5
#     front_fov_deg: float = 30.0  # 전방 ±30도(총 60도)를 전방 감시 영역으로 취급

#     # 하드웨어 미연결 시 지상 로직 검증용 Mock 모드
#     use_mock_lidar: bool = True
#     use_mock_fc: bool = True


# CFG = Config()
