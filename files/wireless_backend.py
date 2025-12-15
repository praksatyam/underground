import serial
import threading
import time
from dataclasses import dataclass

@dataclass
class RobotState:
    left_encoder: int = 0
    right_encoder: int = 0
    timestamp: int = 0
    last_update: float = 0.0

class WirelessRobotBackend:
    def __init__(self, port):
        self.ser = serial.Serial(port, 115200, timeout=0)
        time.sleep(2)

        self.control_state = 0
        self.state = RobotState()
        self.running = True

        threading.Thread(target=self._tx_loop, daemon=True).start()
        threading.Thread(target=self._rx_loop, daemon=True).start()

    def _tx_loop(self):
        while self.running:
            self.ser.write(bytes([0xA0, self.control_state]))
            time.sleep(0.02)  # 50 Hz control

    def _rx_loop(self):
        while self.running:
            line = self.ser.readline().decode(errors="ignore").strip()
            if line.startswith("DATA:"):
                val = line.replace("DATA:", "").split(",")
                print(val)
                # self.state.left_encoder = int(l)
                # self.state.right_encoder = int(r)
                # self.state.timestamp = int(t)
                # self.state.last_update = time.time()

    def request_encoder(self):
        self.ser.write(bytes([0xB0]))

    def set_control(self, state):
        self.control_state = state

    def get_state(self):
        return self.state

    def close(self):
        self.running = False
        self.ser.close()
