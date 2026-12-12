import time
from typing import Dict


class FCBridge:
    def __init__(self, port: str, baud: int, use_mock: bool = True):
        self.port = port
        self.baud = baud
        self.use_mock = use_mock
        self.master = None
        self.last_state = {
            "connected": use_mock,
            "roll_deg": 0.0,
            "pitch_deg": 0.0,
            "yaw_deg": 0.0,
            "battery_v": 11.1,
        }

        if not self.use_mock:
            from pymavlink import mavutil
            self.master = mavutil.mavlink_connection(self.port, baud=self.baud)
            self.master.wait_heartbeat(timeout=3.0)
            self.last_state["connected"] = True

    def poll_state(self) -> Dict:
        if self.use_mock or self.master is None:
            return self.last_state

        while True:
            msg = self.master.recv_match(blocking=False)
            if not msg:
                break
            msg_type = msg.get_type()
            if msg_type == "ATTITUDE":
                self.last_state["roll_deg"] = round(msg.roll * 57.2958, 1)
                self.last_state["pitch_deg"] = round(msg.pitch * 57.2958, 1)
                self.last_state["yaw_deg"] = round(msg.yaw * 57.2958, 1)
            elif msg_type == "SYS_STATUS":
                if msg.voltage_battery > 0:
                    self.last_state["battery_v"] = round(msg.voltage_battery / 1000.0, 2)

        return self.last_state

    def send_velocity_cmd(self, vx: float, vy: float, yaw_rate: float):
        """
        vx: 전진/후진 속도 (m/s)
        vy: 좌/우 속도 (m/s)
        yaw_rate: 회전 각속도 (rad/s)
        """
        if self.use_mock or self.master is None:
            return

        # ArduPilot/MAVLink SET_POSITION_TARGET_LOCAL_NED (속도 제어 마스크 적용)
        from pymavlink import mavutil
        type_mask = (
            mavutil.mavlink.POSITION_TARGET_TYPEMASK_X_IGNORE
            | mavutil.mavlink.POSITION_TARGET_TYPEMASK_Y_IGNORE
            | mavutil.mavlink.POSITION_TARGET_TYPEMASK_Z_IGNORE
            | mavutil.mavlink.POSITION_TARGET_TYPEMASK_AX_IGNORE
            | mavutil.mavlink.POSITION_TARGET_TYPEMASK_AY_IGNORE
            | mavutil.mavlink.POSITION_TARGET_TYPEMASK_AZ_IGNORE
            | mavutil.mavlink.POSITION_TARGET_TYPEMASK_YAW_IGNORE
        )
        self.master.mav.set_position_target_local_ned_send(
            int(time.monotonic() * 1000) & 0xFFFFFFFF,
            self.master.target_system,
            self.master.target_component,
            mavutil.mavlink.MAV_FRAME_BODY_NED,
            type_mask,
            0.0, 0.0, 0.0,
            vx, vy, 0.0,
            0.0, 0.0, 0.0,
            0.0, yaw_rate,
        )

    def stop_safe(self):
        self.send_velocity_cmd(0.0, 0.0, 0.0)

    def close(self):
        self.stop_safe()
        if self.master:
            self.master.close()
