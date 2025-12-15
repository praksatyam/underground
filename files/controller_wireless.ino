/*
 * Controller for Wireless Robot
 * Sends commands via nRF24L01 and receives encoder feedback
 * Connected to laptop via USB serial
 */

#include <SPI.h>
#include <nRF24L01.h>
#include <RF24.h>

// nRF24L01 setup
RF24 radio(9, 10);  // CE, CSN pins
const byte addresses[][6] = {"02001", "02002"};


// Data structure to receive encoder feedback
struct EncoderData {
  long leftPos;
  long rightPos;
  unsigned long timestamp;
};

EncoderData receivedData;

// Timing
unsigned long lastCommandTime = 0;
const unsigned long commandTimeout = 100; // Stop if no command for 100ms
char lastCommand = 'X';

void setup() {
  Serial.begin(115200);
  
  // Wait for serial
  while (!Serial) {
    ;
  }
  
  Serial.println("Controller Starting...");
  
  // Setup radio
  radio.begin();
  radio.openWritingPipe(addresses[1]);      // Write to robot
  radio.openReadingPipe(1, addresses[0]);   // Read from robot
  radio.setPALevel(RF24_PA_MAX);
  radio.setChannel(108);
  radio.setDataRate(RF24_250KBPS);
  radio.startListening();
  
  Serial.println("READY");
  Serial.println("Controller ready! Send commands (W/A/S/D/X/E/R/C/V/0)");
}

void loop() {
  // Check for incoming encoder data
  if (radio.available()) {
    radio.read(&receivedData, sizeof(receivedData));
    
    // Send data to Python in format: DATA:leftPos,rightPos,timestamp
    Serial.print("DATA:");
    Serial.print(receivedData.leftPos);
    Serial.print(",");
    Serial.print(receivedData.rightPos);
    Serial.print(",");
    Serial.println(receivedData.timestamp);
  }
  
  // Check for commands from serial (Python)
  if (Serial.available() > 0) {
    char command = Serial.read();
    
    // Convert to uppercase
    if (command >= 'a' && command <= 'z') {
      command = command - 32;
    }
    
    // Validate command
    if (command == 'W' || command == 'A' || command == 'S' || command == 'D' ||
        command == 'X' || command == 'E' || command == 'R' || command == 'C' ||
        command == 'V' || command == '0') {
      
      sendCommand(command);
      lastCommand = command;
      lastCommandTime = millis();
    }
  }
  
  // Auto-stop if no command received for a while (safety feature)
  if (millis() - lastCommandTime > commandTimeout && lastCommand != 'X') {
    sendCommand('X');
    lastCommand = 'X';
  }
}

void sendCommand(char command) {
  // Stop listening to send
  radio.stopListening();
  
  bool success = radio.write(&command, sizeof(command));
  
  // Start listening again
  radio.startListening();
  
  // Notify Python
  if (success) {
    Serial.print("CMD_OK:");
    Serial.println(command);
  } else {
    Serial.print("CMD_FAIL:");
    Serial.println(command);
  }
}
