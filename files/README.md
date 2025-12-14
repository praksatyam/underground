# Wireless Robot Control with 2D Position Tracking

Complete wireless robot control system using nRF24L01 modules with real-time 2D position tracking based on encoder feedback.

## System Architecture

```
┌─────────────────┐                  ┌──────────────────┐
│  Laptop/PC      │                  │  Robot           │
│                 │                  │                  │
│  ┌───────────┐  │                  │  ┌────────────┐  │
│  │ Pygame    │  │                  │  │  Arduino   │  │
│  │Visualizer │  │  USB             │  │  + Motors  │  │
│  └─────┬─────┘  │  ║               │  │  + Encoders│  │
│        │        │  ║               │  │  + Servos  │  │
│  ┌─────┴─────┐  │  ║               │  │  + nRF24   │  │
│  │ Python    │  │  ║               │  └──────┬─────┘  │
│  │ Backend   │◄─┼──╢               │         │        │
│  └─────┬─────┘  │  ║               │    Wireless     │
│        │        │  ║               │    2.4GHz       │
│  ┌─────┴─────┐  │  ║               │         │        │
│  │Controller │  │  ║               │         ▼        │
│  │ Arduino   │◄─┼──╝               │  [Encoder Data]  │
│  │ + nRF24   │  │                  │         ▲        │
│  └─────┬─────┘  │                  │         │        │
│        │        │                  │    [Commands]    │
│        │        │                  │         │        │
│        └────────┼──────Wireless────┼─────────┘        │
│                 │     2.4GHz       │                  │
└─────────────────┘                  └──────────────────┘
```

## Hardware Requirements

### Robot Side:
- Arduino Mega 2560
- nRF24L01 module
- 2x DC motors with encoders (front wheels)
- 2x DC motors without encoders (back wheels - optional)
- Motor driver (L298N or similar)
- 4x Servo motors (neck and arm control)
- Power supply (suitable for motors)

### Controller Side:
- Arduino (Uno/Nano/Mega)
- nRF24L01 module
- USB cable to connect to laptop

### Laptop/PC:
- Python 3.7+
- USB port

## Software Dependencies

### Python Libraries:
```bash
pip install pygame pyserial
```

## File Description

1. **robot_wireless.ino** - Arduino code for the robot
   - Receives commands via nRF24L01
   - Controls motors and servos
   - Reads encoders
   - Sends encoder data back wirelessly

2. **controller_wireless.ino** - Arduino code for controller
   - Connected to laptop via USB
   - Receives commands from Python via serial
   - Transmits commands to robot via nRF24L01
   - Receives encoder data from robot
   - Forwards encoder data to Python

3. **wireless_backend.py** - Python backend
   - Handles serial communication with controller
   - Processes encoder data
   - Calculates 2D position using odometry
   - Manages robot state

4. **wireless_visualizer.py** - Pygame visualization
   - Real-time 2D position display
   - Shows robot orientation and path
   - Interactive controls
   - Position history trail

## Setup Instructions

### Step 1: Wire the nRF24L01 Modules

#### Robot Arduino (Mega 2560):
```
nRF24L01 Pin  →  Arduino Pin
VCC           →  3.3V (NOT 5V!)
GND           →  GND
CE            →  Digital 7
CSN           →  Digital 8
SCK           →  Digital 52
MOSI          →  Digital 51
MISO          →  Digital 50
```

#### Controller Arduino:
```
nRF24L01 Pin  →  Arduino Pin
VCC           →  3.3V (NOT 5V!)
GND           →  GND
CE            →  Digital 7
CSN           →  Digital 8
SCK           →  Digital 13
MOSI          →  Digital 11
MISO          →  Digital 12
```

**Important Notes:**
- nRF24L01 modules MUST be powered with 3.3V, NOT 5V!
- Consider using nRF24L01+ modules with external antenna for better range
- Add 10µF capacitor between VCC and GND on nRF24 for stability

### Step 2: Upload Arduino Sketches

1. Open Arduino IDE
2. Install RF24 library: `Sketch → Include Library → Manage Libraries → Search "RF24"`
3. Upload `robot_wireless.ino` to the robot Arduino
4. Upload `controller_wireless.ino` to the controller Arduino

### Step 3: Configure Robot Parameters

In `wireless_backend.py`, adjust these parameters to match your robot:

```python
# Robot physical parameters
WHEEL_DIAMETER_MM = 65.0      # Your wheel diameter
WHEEL_BASE_MM = 150.0         # Distance between left/right wheels
ENCODER_TICKS_PER_REV = 360   # Encoder resolution
```

### Step 4: Run the Visualizer

1. Connect controller Arduino to laptop via USB
2. Power on the robot
3. Run the Python visualizer:

```bash
python wireless_visualizer.py
```

The visualizer will:
- Auto-detect the controller Arduino
- Wait for the robot connection
- Display the 2D position in real-time

## Usage

### Keyboard Controls:

**Movement:**
- `W` - Move forward
- `S` - Move backward
- `A` - Turn left
- `D` - Turn right
- Release keys to stop

**Servos:**
- `E` - Front arm clamp
- `R` - Front arm unclamp
- `C` - Front neck duck
- `V` - Front neck lift

**System:**
- `0` - Reset position to origin
- `Mouse Wheel` - Zoom in/out
- `ESC` - Exit

### Visualizer Display:

**Map Area (Left):**
- Red line: X-axis
- Green line: Y-axis
- Blue polygon: Robot body
- Yellow arrow: Robot heading
- Blue trail: Position history

**Info Panel (Right):**
- X/Y position in millimeters
- Heading angle in degrees
- Distance from origin
- Encoder values
- Current scale
- Last update time

## Troubleshooting

### No connection to controller:
- Check USB cable
- Verify correct COM port
- Check if controller Arduino is powered
- Look for "READY" message in serial monitor

### Robot not responding:
- Check nRF24L01 wiring (especially VCC = 3.3V!)
- Verify both radios are on same channel (108)
- Check robot power supply
- Reduce distance between modules (< 50m)
- Add capacitor to nRF24 VCC

### Encoder data not updating:
- Check encoder wiring to interrupt pins
- Verify encoder power supply
- Test encoders with Arduino serial monitor
- Check encoder ISR functions

### Position drift:
- Calibrate `WHEEL_DIAMETER_MM`
- Calibrate `WHEEL_BASE_MM`
- Verify `ENCODER_TICKS_PER_REV`
- Check for wheel slippage
- Ensure both motors run at same speed

### Radio transmission errors:
- Reduce transmission interval in robot code
- Add delays between radio operations
- Check for electromagnetic interference
- Use shielded cables for motors
- Add capacitors across motor terminals

## Advanced Configuration

### Adjusting Transmission Rate:

In `robot_wireless.ino`, change:
```cpp
const unsigned long transmitInterval = 50; // milliseconds
```

Lower = more updates (more battery use)
Higher = fewer updates (less smooth visualization)

### Adjusting Scale:

In visualizer, use mouse wheel or modify:
```python
self.scale = 0.5  # pixels per mm
```

### Adding More Commands:

1. Add command case in `robot_wireless.ino`:
```cpp
case 'T':
  // Your function
  break;
```

2. Add to valid commands in `controller_wireless.ino` and `wireless_backend.py`

3. Add key binding in `wireless_visualizer.py`

## Performance Tips

1. **Battery Life:**
   - Reduce transmission rate
   - Use RF24_PA_LOW power setting
   - Add auto-sleep when idle

2. **Range:**
   - Use nRF24L01+PA+LNA modules
   - Raise antennas vertically
   - Avoid obstacles between modules

3. **Accuracy:**
   - Calibrate wheel parameters carefully
   - Use high-resolution encoders
   - Implement PID motor control
   - Add IMU for heading correction

## Future Enhancements

- [ ] Add IMU for improved odometry
- [ ] Implement SLAM mapping
- [ ] Add obstacle detection visualization
- [ ] Save/load position logs
- [ ] Multiple robot support
- [ ] Path planning interface
- [ ] Battery level monitoring
- [ ] Video feed integration

## License

Open source - feel free to modify and improve!

## Credits

Built using:
- RF24 library for nRF24L01
- Pygame for visualization
- PySerial for communication
