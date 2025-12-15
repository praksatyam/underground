# Single Motor Test Setup

## Quick Test Guide

This simplified setup tests ONE motor with encoder feedback wirelessly.

## Hardware Setup

### Robot Arduino:
- Motor connected to pins 7 (pos), 4 (neg), 6 (PWM)
- Encoder connected to pins 2 (A), 3 (B)
- nRF24L01 on pins 9 (CE), 10 (CSN)

### Controller Arduino:
- nRF24L01 on pins 7 (CE), 8 (CSN)
- USB connection to laptop

## Wiring Reference

```
MOTOR DRIVER → ARDUINO
Positive      → Pin 7
Negative      → Pin 4
PWM/Enable    → Pin 6
GND           → GND

ENCODER → ARDUINO
Channel A → Pin 2 (interrupt)
Channel B → Pin 3 (interrupt)
VCC       → 5V
GND       → GND

nRF24L01 (ROBOT) → ARDUINO
VCC  → 3.3V (IMPORTANT!)
GND  → GND
CE   → Pin 9
CSN  → Pin 10
SCK  → Pin 52 (Mega) or 13 (Uno)
MOSI → Pin 51 (Mega) or 11 (Uno)
MISO → Pin 50 (Mega) or 12 (Uno)
```

## Upload Steps

1. **Upload to Robot Arduino:**
   ```
   File: robot_wireless_single_motor_test.ino
   ```

2. **Upload to Controller Arduino:**
   ```
   File: controller_wireless.ino (same as before)
   ```

3. **Run Python Visualizer:**
   ```bash
   python single_motor_test_visualizer.py
   ```

## Controls

- **W** - Motor Forward
- **S** - Motor Backward  
- **X** - Stop Motor
- **0** - Reset Encoder to 0
- **ESC** - Exit

## What You'll See

1. **Encoder Bar (Left):** Visual representation of encoder position
   - Green = Positive direction
   - Red = Negative direction

2. **Graph (Top Right):** Encoder position history over time

3. **Status Panel (Bottom Right):**
   - Current encoder position
   - Velocity estimate
   - Last update time

## Testing Procedure

1. Power on robot
2. Connect controller to laptop
3. Run visualizer
4. Press **W** - motor should spin forward
5. Watch encoder count increase
6. Press **S** - motor should spin backward
7. Watch encoder count decrease
8. Press **0** - encoder resets to 0

## Troubleshooting

### No encoder movement:
- Check encoder wiring (especially VCC/GND)
- Verify encoder is connected to pins 2 & 3
- Test encoder by spinning wheel manually
- Check interrupt attachment in code

### Motor doesn't run:
- Check motor driver wiring
- Verify power supply to motor driver
- Check pins 4, 6, 7 connections
- Test with simple digitalWrite before wireless

### No wireless connection:
- Verify nRF24L01 on 3.3V (NOT 5V!)
- Check SPI pin connections
- Add 10µF capacitor to nRF24 power
- Reduce distance between modules
- Check address matches: "02001" and "02002"

### Encoder counts wrong direction:
- Swap encoder A and B wires
- OR change ISR logic in code

## Serial Monitor Output

### Robot Arduino should show:
```
Robot Wireless Control Starting...
Robot ready! Listening for commands...
Received Command: W
>>> MOTOR FORWARD (Speed: 200)
TX OK | Encoder: 123 | Time: 5000
```

### Controller Arduino should show:
```
Controller Starting...
READY
Controller ready!
DATA:123,0,5000
CMD_OK:W
```

## Next Steps

Once single motor test works:
1. Add second motor
2. Test differential drive
3. Enable full robot code
4. Use full visualizer

## Common Issues & Fixes

**Encoder jumps randomly:**
- Add pull-up resistors (4.7kΩ) on encoder lines
- Shorten encoder wires
- Add bypass capacitor (0.1µF) on encoder power

**Motor stutters:**
- Check power supply capacity
- Add capacitors across motor terminals (0.1µF)
- Check motor driver current rating
- Lower PWM speed for testing

**Connection drops:**
- Move modules closer together
- Check nRF24 antenna orientation
- Add capacitor to nRF24 power
- Avoid obstacles between modules

## Success Criteria

✅ Motor responds to W/S commands  
✅ Encoder counts up when forward  
✅ Encoder counts down when backward  
✅ Data updates every ~50ms  
✅ No random encoder jumps  
✅ Motor stops on key release  

Once all these work, you're ready for full robot!
