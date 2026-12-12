import time
from config import CFG
from lidar_detector import LidarDetector
from nav_event_engine import NavEventEngine
from fc_bridge import FCBridge
from viz_server import VizServer


def main():
    lidar = LidarDetector(CFG.lidar_port, CFG.lidar_baud, use_mock=CFG.use_mock_lidar)
    engine = NavEventEngine(CFG)
    fc = FCBridge(CFG.fc_port, CFG.fc_baud, use_mock=CFG.use_mock_fc)
    viz = VizServer(CFG.viz_host, CFG.viz_port, fps=CFG.viz_fps)

    viz.start_in_background()
    period = 1.0 / max(1.0, CFG.loop_hz)
    print(f"모니터 접속 주소: http://<라즈베리파이_Tailscale_IP>:{CFG.viz_port}")

    try:
        while True:
            t0 = time.monotonic()

            perception = lidar.update()
            fc_state = fc.poll_state()
            cmd = engine.step(perception, fc_state)
            fc.send_velocity_cmd(cmd["vx"], cmd["vy"], cmd["yaw_rate"])

            payload = {
                **perception,
                **cmd,
                "battery_v": fc_state.get("battery_v", 0.0),
            }
            viz.update_payload(payload)

            elapsed = time.monotonic() - t0
            sleep_time = max(0.0, period - elapsed)
            time.sleep(sleep_time)
    except KeyboardInterrupt:
        print("\n종료 신호 수신 -> 안전 정지 명령 송출")
    finally:
        fc.close()
        lidar.close()


if __name__ == "__main__":
    main()
