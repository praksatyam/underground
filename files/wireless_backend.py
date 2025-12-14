"""
Wireless Robot Backend - Communicates with controller Arduino
Handles sending commands and receiving encoder feedback
"""

import serial
import serial.tools.list_ports
import threading
import time
import math
from dataclasses import dataclass
from typing import Optional, Callable


@dataclass
class RobotState:
    """Data class to hold robot state"""
    left_encoder: int = 0
    right_encoder: int = 0
    x_position: float = 0.0  # Position in 2D space (mm)
    y_position: float = 0.0
    heading: float = 0.0  # Heading angle in radians
    timestamp: int = 0
    last_update: float = 0.0


class WirelessRobotBackend:
    """Backend class for wireless robot communication"""
    
    # Robot physical parameters
    WHEEL_DIAMETER_MM = 65.0  # Adjust based on your robot
    WHEEL_BASE_MM = 150.0     # Distance between wheels (adjust)
    ENCODER_TICKS_PER_REV = 360  # Encoder ticks per wheel revolution (adjust)
    
    def __init__(self, port: Optional[str] = None, baudrate: int = 115200):
        """
        Initialize wireless robot backend
        
        Args:
            port: Serial port name. If None, will attempt to auto-detect
            baudrate: Serial communication baudrate
        """
        self.port = port
        self.baudrate = baudrate
        self.serial_connection: Optional[serial.Serial] = None
        self.running = False
        self.read_thread: Optional[threading.Thread] = None
        
        # Robot state
        self.state = RobotState()
        self.state_lock = threading.Lock()
        
        # Previous encoder values for odometry
        self.prev_left_encoder = 0
        self.prev_right_encoder = 0
        
        # Callbacks
        self.state_update_callback: Optional[Callable] = None
        
        # Command throttling
        self.last_command_time = 0
        self.min_command_interval = 0.05  # 50ms
        
    def find_arduino_port(self) -> Optional[str]:
        """Auto-detect Arduino controller port"""
        ports = serial.tools.list_ports.comports()
        
        for port in ports:
            if 'Arduino' in port.description or 'CH340' in port.description or 'USB' in port.description:
                print(f"Found Arduino on {port.device}: {port.description}")
                return port.device
        
        if ports:
            print(f"No Arduino detected, using first available: {ports[0].device}")
            return ports[0].device
        
        return None
    
    def connect(self) -> bool:
        """
        Connect to controller Arduino
        
        Returns:
            True if connection successful, False otherwise
        """
        if self.port is None:
            self.port = self.find_arduino_port()
        
        if self.port is None:
            print("No serial ports found!")
            return False
        
        try:
            self.serial_connection = serial.Serial(
                self.port, 
                self.baudrate, 
                timeout=1
            )
            time.sleep(2)  # Wait for Arduino to reset
            
            # Wait for READY signal
            start_time = time.time()
            while time.time() - start_time < 5:
                if self.serial_connection.in_waiting > 0:
                    line = self.serial_connection.readline().decode('utf-8', errors='ignore').strip()
                    if "READY" in line:
                        break
            
            print(f"Connected to controller on {self.port}")
            
            # Start reading thread
            self.running = True
            self.read_thread = threading.Thread(target=self._read_loop, daemon=True)
            self.read_thread.start()
            
            return True
            
        except serial.SerialException as e:
            print(f"Failed to connect to {self.port}: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from controller"""
        self.running = False
        
        if self.read_thread:
            self.read_thread.join(timeout=2)
        
        if self.serial_connection and self.serial_connection.is_open:
            self.serial_connection.close()
            print("Disconnected from controller")
    
    def _read_loop(self):
        """Background thread for reading serial data"""
        while self.running and self.serial_connection and self.serial_connection.is_open:
            try:
                if self.serial_connection.in_waiting > 0:
                    line = self.serial_connection.readline().decode('utf-8', errors='ignore').strip()
                    
                    if line:
                        self._parse_serial_data(line)
                        
            except Exception as e:
                print(f"Error reading serial: {e}")
                time.sleep(0.1)
    
    def _parse_serial_data(self, line: str):
        """Parse incoming serial data"""
        # Format: DATA:leftPos,rightPos,timestamp
        if line.startswith("DATA:"):
            try:
                data_str = line[5:]  # Remove "DATA:" prefix
                parts = data_str.split(',')
                
                if len(parts) == 3:
                    left_enc = int(parts[0])
                    right_enc = int(parts[1])
                    timestamp = int(parts[2])
                    
                    # Update odometry
                    self._update_odometry(left_enc, right_enc)
                    
                    with self.state_lock:
                        self.state.left_encoder = left_enc
                        self.state.right_encoder = right_enc
                        self.state.timestamp = timestamp
                        self.state.last_update = time.time()
                    
                    # Call callback if registered
                    if self.state_update_callback:
                        self.state_update_callback(self.get_state())
                        
            except Exception as e:
                print(f"Error parsing encoder data: {e} - Line: {line}")
        
        elif line.startswith("CMD_OK:"):
            pass  # Command acknowledged
        
        elif line.startswith("CMD_FAIL:"):
            print(f"Command failed: {line[9:]}")
        
        else:
            # Print other messages from controller
            print(f"Controller: {line}")
    
    def _update_odometry(self, left_enc: int, right_enc: int):
        """
        Update robot position using differential drive odometry
        
        Args:
            left_enc: Left encoder value
            right_enc: Right encoder value
        """
        # Calculate encoder deltas
        delta_left = left_enc - self.prev_left_encoder
        delta_right = right_enc - self.prev_right_encoder
        
        # Convert encoder ticks to distance
        mm_per_tick = (math.pi * self.WHEEL_DIAMETER_MM) / self.ENCODER_TICKS_PER_REV
        
        distance_left = delta_left * mm_per_tick
        distance_right = delta_right * mm_per_tick
        
        # Calculate center distance and rotation
        distance_center = (distance_left + distance_right) / 2.0
        delta_theta = (distance_right - distance_left) / self.WHEEL_BASE_MM
        
        with self.state_lock:
            # Update heading
            self.state.heading += delta_theta
            
            # Update position
            self.state.x_position += distance_center * math.cos(self.state.heading)
            self.state.y_position += distance_center * math.sin(self.state.heading)
        
        # Store current encoder values
        self.prev_left_encoder = left_enc
        self.prev_right_encoder = right_enc
    
    def send_command(self, command: str):
        """
        Send command to robot via controller
        
        Args:
            command: Command character ('W', 'A', 'S', 'D', 'X', etc.)
        """
        if not self.serial_connection or not self.serial_connection.is_open:
            print("Not connected to controller")
            return
        
        command = command.upper()
        
        # Validate command
        valid_commands = ['W', 'A', 'S', 'D', 'X', 'E', 'R', 'C', 'V', '0']
        if command not in valid_commands:
            print(f"Invalid command: {command}")
            return
        
        # Throttle commands
        current_time = time.time()
        if current_time - self.last_command_time < self.min_command_interval:
            return
        
        try:
            self.serial_connection.write(command.encode())
            self.last_command_time = current_time
            
        except Exception as e:
            print(f"Error sending command: {e}")
    
    def reset_position(self):
        """Reset robot position to origin"""
        with self.state_lock:
            self.state.x_position = 0.0
            self.state.y_position = 0.0
            self.state.heading = 0.0
        
        # Send reset command to robot
        self.send_command('0')
        
        # Reset previous encoder values
        self.prev_left_encoder = self.state.left_encoder
        self.prev_right_encoder = self.state.right_encoder
    
    def get_state(self) -> RobotState:
        """Get current robot state (thread-safe)"""
        with self.state_lock:
            # Return a copy
            return RobotState(
                left_encoder=self.state.left_encoder,
                right_encoder=self.state.right_encoder,
                x_position=self.state.x_position,
                y_position=self.state.y_position,
                heading=self.state.heading,
                timestamp=self.state.timestamp,
                last_update=self.state.last_update
            )
    
    def set_state_callback(self, callback: Callable):
        """Set callback for state updates"""
        self.state_update_callback = callback
    
    def is_connected(self) -> bool:
        """Check if connected to controller"""
        return self.serial_connection is not None and self.serial_connection.is_open


# Example usage
if __name__ == "__main__":
    backend = WirelessRobotBackend(port = '/dev/ttyACM0')
    
    def on_state_update(state: RobotState):
        print(f"Pos: ({state.x_position:.1f}, {state.y_position:.1f}) "
              f"Heading: {math.degrees(state.heading):.1f}° "
              f"Encoders: L={state.left_encoder} R={state.right_encoder}")
    
    backend.set_state_callback(on_state_update)
    
    if backend.connect():
        print("Commands: W(fwd) S(back) A(left) D(right) X(stop) 0(reset) Q(quit)")
        
        try:
            while True:
                cmd = input("Command: ").strip().upper()
                
                if cmd == 'Q':
                    break
                elif cmd in ['W', 'A', 'S', 'D', 'X', 'E', 'R', 'C', 'V', '0']:
                    backend.send_command(cmd)
                else:
                    print("Invalid command")
                    
        except KeyboardInterrupt:
            print("\nExiting...")
        
        finally:
            backend.disconnect()
    else:
        print("Failed to connect to controller")
