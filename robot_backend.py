"""
Robot Backend - Python script for communicating with Arduino controller
Handles serial communication and robot state management
"""

import serial
import serial.tools.list_ports
import threading
import time
from dataclasses import dataclass
from typing import Optional, Callable


@dataclass
class RobotState:
    """Data class to hold robot state"""
    position: int = 0
    velocity: int = 0
    motor_state: int = 0  # 0=stopped, 1=forward, -1=backward
    is_moving: bool = False
    last_update: float = 0.0


class RobotBackend:
    """Backend class for robot communication"""
    
    def __init__(self, port: Optional[str] = None, baudrate: int = 115200):
        """
        Initialize robot backend
        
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
        
        # Callbacks
        self.state_update_callback: Optional[Callable] = None
        
        # Command queue
        self.last_command = None
        self.last_command_time = 0
        
    def find_arduino_port(self) -> Optional[str]:
        """Auto-detect Arduino port"""
        ports = serial.tools.list_ports.comports()
        
        for port in ports:
            # Look for common Arduino identifiers
            if 'Arduino' in port.description or 'CH340' in port.description or 'USB' in port.description:
                print(f"Found potential Arduino on {port.device}: {port.description}")
                return port.device
        
        # If no Arduino found, return first available port
        if ports:
            print(f"No Arduino detected, using first available: {ports[0].device}")
            return ports[0].device
        
        return None
    
    def connect(self) -> bool:
        """
        Connect to Arduino controller
        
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
            
            print(f"Connected to {self.port}")
            
            # Start reading thread
            self.running = True
            self.read_thread = threading.Thread(target=self._read_loop, daemon=True)
            self.read_thread.start()
            
            return True
            
        except serial.SerialException as e:
            print(f"Failed to connect to {self.port}: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from Arduino"""
        self.running = False
        
        if self.read_thread:
            self.read_thread.join(timeout=2)
        
        if self.serial_connection and self.serial_connection.is_open:
            self.serial_connection.close()
            print("Disconnected from Arduino")
    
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
        # Format: DATA:position,velocity,motorState,isMoving
        if line.startswith("DATA:"):
            try:
                data_str = line[5:]  # Remove "DATA:" prefix
                parts = data_str.split(',')
                
                if len(parts) == 4:
                    with self.state_lock:
                        self.state.position = int(parts[0])
                        self.state.velocity = int(parts[1])
                        self.state.motor_state = int(parts[2])
                        self.state.is_moving = (parts[3] == '1')
                        self.state.last_update = time.time()
                    
                    # Call callback if registered
                    if self.state_update_callback:
                        self.state_update_callback(self.get_state())
                        
            except Exception as e:
                print(f"Error parsing data: {e} - Line: {line}")
        
        elif line.startswith("CMD_SENT:"):
            print(f"Command sent: {line[9:]}")
        
        elif line.startswith("CMD_FAILED:"):
            print(f"Command failed: {line[11:]}")
        
        elif line == "TIMEOUT":
            print("Robot communication timeout")
        
        else:
            # Print other messages from Arduino
            print(f"Arduino: {line}")
    
    def send_command(self, command: str):
        """
        Send command to robot
        
        Args:
            command: Command character ('W', 'S', 'X')
        """
        if not self.serial_connection or not self.serial_connection.is_open:
            print("Not connected to Arduino")
            return
        
        command = command.upper()
        
        if command not in ['W', 'S', 'X']:
            print(f"Invalid command: {command}")
            return
        
        # Throttle commands to avoid flooding
        current_time = time.time()
        if current_time - self.last_command_time < 0.05:  # 50ms minimum between commands
            return
        
        try:
            self.serial_connection.write(command.encode())
            self.last_command = command
            self.last_command_time = current_time
            
        except Exception as e:
            print(f"Error sending command: {e}")
    
    def get_state(self) -> RobotState:
        """Get current robot state (thread-safe)"""
        with self.state_lock:
            # Return a copy to avoid threading issues
            return RobotState(
                position=self.state.position,
                velocity=self.state.velocity,
                motor_state=self.state.motor_state,
                is_moving=self.state.is_moving,
                last_update=self.state.last_update
            )
    
    def set_state_callback(self, callback: Callable):
        """Set callback for state updates"""
        self.state_update_callback = callback
    
    def is_connected(self) -> bool:
        """Check if connected to Arduino"""
        return self.serial_connection is not None and self.serial_connection.is_open


# Example usage
if __name__ == "__main__":
    # Create backend
    backend = RobotBackend(port = '/dev/ttyACM0')
    
    # Define callback for state updates
    def on_state_update(state: RobotState):
        print(f"Position: {state.position}, Velocity: {state.velocity}, "
              f"Motor: {state.motor_state}, Moving: {state.is_moving}")
    
    backend.set_state_callback(on_state_update)
    
    # Connect
    if backend.connect():
        print("Backend running. Commands: W (forward), S (backward), X (stop), Q (quit)")
        
        try:
            while True:
                cmd = input("Command: ").strip().upper()
                
                if cmd == 'Q':
                    break
                elif cmd in ['W', 'S', 'X']:
                    backend.send_command(cmd)
                else:
                    print("Invalid command")
                    
        except KeyboardInterrupt:
            print("\nExiting...")
        
        finally:
            backend.disconnect()
    else:
        print("Failed to connect to Arduino")
