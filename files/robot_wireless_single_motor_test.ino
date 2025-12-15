/*
 * Robot Wireless Control - SINGLE MOTOR TEST VERSION
 * Tests one motor with encoder feedback via nRF24L01
 */

#include <SPI.h>
#include <nRF24L01.h>
#include <RF24.h>

// nRF24L01 setup
RF24 radio(9, 10);  // CE, CSN pins
const byte addresses[][6] = {"02001", "02002"};

// Single Test Motor (Left Motor)
const int motor_pos = 7;
const int motor_neg = 4;
const int motor_pwm = 6;
const int motor_sig_a = 2;
const int motor_sig_b = 3;

// Motor speed
int motor_speed = 200;

// Encoder position
volatile long enc_position = 0;

// Data structure to send encoder feedback
struct EncoderData {
  long leftPos;
  long rightPos;  // Set to 0 for single motor test
  unsigned long timestamp;
};

EncoderData encoderData;

// Timing
unsigned long lastTransmitTime = 0;
const unsigned long transmitInterval = 50; // Send data every 50ms

void setup() {
  Serial.begin(115200);
  // Setup motor pins
  pinMode(motor_pos, OUTPUT);
  pinMode(motor_neg, OUTPUT);
  pinMode(motor_pwm, OUTPUT);
  
  // Setup encoder pins
  pinMode(motor_sig_a, INPUT_PULLUP);
  pinMode(motor_sig_b, INPUT_PULLUP);
  
  // Attach interrupts for encoder
  attachInterrupt(digitalPinToInterrupt(motor_sig_a), encoderISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(motor_sig_b), encoderISR, CHANGE);
  
  // Initialize motor to stopped
  stopMotor();
  
  // Setup radio
  radio.begin();
  radio.openWritingPipe(addresses[1]);      // Write to controller
  radio.openReadingPipe(1, addresses[0]);   // Read from controller
  radio.setPALevel(RF24_PA_MAX);
  radio.setChannel(108);
  radio.setDataRate(RF24_250KBPS);
  radio.startListening();
  
  Serial.println("Robot ready! Listening for commands...");
  Serial.println();
}

void loop() {
  // Check for incoming commands
  if (radio.available()) {
    char command = 0;
    radio.read(&command, sizeof(command));
    
    Serial.print("Received Command: ");
    Serial.println(command);
    
    processCommand(command);
  }
  
  // Periodically send encoder data back
  // unsigned long currentTime = millis();
  // if (currentTime - lastTransmitTime >= transmitInterval) {
  //   sendEncoderData();
  //   lastTransmitTime = currentTime;
  // }
}

void processCommand(char command) {
  switch(command) {
    case 'W':
    case 'w':
      moveForward();
      break;
    case 'S':
    case 's':
      moveBackward();
      break;
    case 'X':
    case 'x':
      stopMotor();
      break;
    case '0':
      resetEncoder();
      break;
    default:
      Serial.print("Unknown command: ");
      Serial.println(command);
      break;
  }
}

void sendEncoderData() {
  noInterrupts();
  encoderData.leftPos = enc_position;
  interrupts();

  encoderData.rightPos = 0;
  encoderData.timestamp = millis();

  radio.stopListening();
  delayMicroseconds(150);

  bool success = radio.write(&encoderData, sizeof(encoderData));

  radio.startListening();

  if (success) {
    Serial.println("TX OK");
  } else {
    Serial.println("TX FAILED");
  }
}


// Motor control functions
void moveForward() {
  digitalWrite(motor_pos, HIGH);
  digitalWrite(motor_neg, LOW);
  analogWrite(motor_pwm, motor_speed);
  
  Serial.print(">>> MOTOR FORWARD (Speed: ");
  Serial.print(motor_speed);
  Serial.println(")");
}

void moveBackward() {
  digitalWrite(motor_pos, LOW);
  digitalWrite(motor_neg, HIGH);
  analogWrite(motor_pwm, motor_speed);
  
  Serial.print(">>> MOTOR BACKWARD (Speed: ");
  Serial.print(motor_speed);
  Serial.println(")");
}

void stopMotor() {
  digitalWrite(motor_pos, LOW);
  digitalWrite(motor_neg, LOW);
  analogWrite(motor_pwm, 0);
  
  Serial.println(">>> MOTOR STOPPED");
}

void resetEncoder() {
  enc_position = 0;
  Serial.println(">>> ENCODER RESET TO 0");
}

// Encoder ISR
void encoderISR() {
  static int lastEncoded = 0;
  
  int MSB = digitalRead(motor_sig_a);
  int LSB = digitalRead(motor_sig_b);
  
  int encoded = (MSB << 1) | LSB;
  int sum = (lastEncoded << 2) | encoded;
  
  // Forward direction
  if (sum == 0b1101 || sum == 0b0100 || sum == 0b0010 || sum == 0b1011) {
    enc_position++;
  }
  // Backward direction
  if (sum == 0b1110 || sum == 0b0111 || sum == 0b0001 || sum == 0b1000) {
    enc_position--;
  }
  
  lastEncoded = encoded;
}
