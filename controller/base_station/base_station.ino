#include <SPI.h>
#include <nRF24L01.h>
#include <RF24.h>

RF24 radio(9, 10); // CE, CSN

const byte addresses[][6] = {"02001", "02002"};  

void setup() {
  Serial.begin(115200);
  
  Serial.println("Starting base station...");
  if (!radio.begin()) {
    Serial.println("radio hardware NOT responding");
    while (1); // halt if radio fails
  } else {
    Serial.println("radio hardware OK");
  }
  
  radio.openWritingPipe(addresses[0]);     
  radio.openReadingPipe(1, addresses[1]);   
  radio.setPALevel(RF24_PA_MIN);
  radio.setChannel(108);
  radio.setDataRate(RF24_250KBPS);
  
  Serial.println("Base station ready!");
  Serial.println("Commands:");
  Serial.println("  W - Forward");
  Serial.println("  S - Backward");
  Serial.println("  A - Servo Left");
  Serial.println("  D - Servo Right");
  Serial.println("  X - Stop");
  Serial.println("  M - Test measurement");
}

void loop() {
  // Listen for command from Serial Monitor
  if (Serial.available() > 0) {
    char c = Serial.read();
    
    // Ignore newline and carriage return characters
    if (c == '\n' || c == '\r') {
      return;
    }
    
    // Convert to uppercase
    c = toupper(c);
    
    // Only send valid commands
    if (c == 'W' || c == 'S' || c == 'A' || c == 'D' || c == 'X' || c == 'M') {
      radio.stopListening();
      
      bool ok = radio.write(&c, sizeof(c));
      
      if (ok) {
        Serial.print("Sent command: ");
        Serial.print(c);
        Serial.println(" - OK");
      } else {
        Serial.print("Command: ");
        Serial.print(c);
        Serial.println(" - FAILED");
      }
      
      // If measurement command was sent, wait for response
      if (c == 'M') {
        radio.startListening();  
        unsigned long start = millis();
        bool timeout = false;
        
        while (!radio.available()) {
          if (millis() - start > 200) {
            timeout = true;
            break;
          }
        }
        
        if (!timeout) {
          float measurement;
          radio.read(&measurement, sizeof(measurement));
          Serial.print("Measurement received: ");
          Serial.println(measurement);
        } else {
          Serial.println("Measurement timeout!");
        }
      }
      
      delay(50); // Small delay to prevent command flooding
    } else {
      Serial.print("Invalid command: ");
      Serial.println(c);
    }
  }
}
