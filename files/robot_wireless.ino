/*
 * Robot Wireless Control with Encoder Feedback
 * Receives commands via nRF24L01 and transmits encoder positions
 */

#include <Servo.h>
#include <SPI.h>
#include <nRF24L01.h>
#include <RF24.h>

// nRF24L01 setup
RF24 radio(9, 10);  // CE, CSN pins
const byte addresses[][6] = {"02001", "02002"};

// Front Left Motor
// const int front_left_pos = 30;
// const int front_left_neg = 31;
// const int front_left_pwm = 9;
// const int front_left_sig_a = 2;
// const int front_left_sig_b = 3;

// TEST:
const int front_left_pos = 7;
const int front_left_neg = 4;
const int front_left_pwm = 6;
const int front_left_sig_a = 2;
const int front_left_sig_b = 3;


// Front Right Motor
const int front_right_pos = 32;
const int front_right_neg = 33;
const int front_right_pwm = 10;
const int front_right_sig_a = 19;
const int front_right_sig_b = 18;

// Motor speed
int motor_speed = 200;

// Encoder positions
volatile long left_enc_position = 0;
volatile long right_enc_position = 0;

// Neck Servos
const int neck_front_pwm = 5;
const int neck_back_pwm = 6;
Servo neckFrontServo;
Servo neckBackServo;
int neckFrontPosition = 90;
int neckBackPosition = 90;
int neck_steps = 5;

// Arm Servos
const int arm_front_pwm = 4;
const int arm_back_pwm = 7;
Servo armFrontServo;
Servo armBackServo;
int armFrontPosition = 90;
int armBackPosition = 90;
int arm_steps = 5;

// Data structure to send encoder feedback
struct EncoderData {
  long leftPos;
  long rightPos;
  unsigned long timestamp;
};

EncoderData encoderData;

// Timing
unsigned long lastTransmitTime = 0;
const unsigned long transmitInterval = 50; // Send data every 50ms

void setup() {
  Serial.begin(115200);
  Serial.println("Robot Wireless Control Starting...");
  
  // Setup motor pins
  pinMode(front_left_pos, OUTPUT);
  pinMode(front_left_neg, OUTPUT);
  pinMode(front_left_pwm, OUTPUT);
  pinMode(front_right_pos, OUTPUT);
  pinMode(front_right_neg, OUTPUT);
  pinMode(front_right_pwm, OUTPUT);
  
  // Setup encoder pins
  pinMode(front_left_sig_a, INPUT_PULLUP);
  pinMode(front_left_sig_b, INPUT_PULLUP);
  pinMode(front_right_sig_a, INPUT_PULLUP);
  pinMode(front_right_sig_b, INPUT_PULLUP);
  
  // Attach interrupts
  attachInterrupt(digitalPinToInterrupt(front_left_sig_a), leftEncoderISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(front_left_sig_b), leftEncoderISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(front_right_sig_a), rightEncoderISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(front_right_sig_b), rightEncoderISR, CHANGE);
  
  // Attach servos
  neckFrontServo.attach(neck_front_pwm);
  neckBackServo.attach(neck_back_pwm);
  armFrontServo.attach(arm_front_pwm);
  armBackServo.attach(arm_back_pwm);
  
  // Initialize servos
  neckFrontServo.write(neckFrontPosition);
  neckBackServo.write(neckBackPosition);
  armFrontServo.write(armFrontPosition);
  armBackServo.write(armBackPosition);
  
  // Initialize motors to stopped
  stopAllMotors();
  
  // Setup radio
  radio.begin();
  radio.openWritingPipe(addresses[1]);      // Write to controller
  radio.openReadingPipe(1, addresses[0]);   // Read from controller
  radio.setPALevel(RF24_PA_MAX);
  radio.setChannel(108);
  radio.setDataRate(RF24_250KBPS);
  radio.startListening();
  
  Serial.println("Robot ready! Listening for commands...");
}

void loop() {
  // Check for incoming commands
  if (radio.available()) {
    char command = 0;
    radio.read(&command, sizeof(command));
    
    Serial.print("Command: ");
    Serial.println(command);
    
    processCommand(command);
  }
  
  // Periodically send encoder data back
  unsigned long currentTime = millis();
  if (currentTime - lastTransmitTime >= transmitInterval) {
    sendEncoderData();
    lastTransmitTime = currentTime;
  }
}

void processCommand(char command) {
  switch(command) {
    case 'W':
      moveFrontForward();
      break;
    case 'S':
      moveFrontBackward();
      break;
    case 'D':
      moveFrontRight();
      break;
    case 'A':
      moveFrontLeft();
      break;
    case 'X':
      stopAllMotors();
      break;
    case 'E':
      clampFront();
      break;
    case 'R':
      unClampFront();
      break;
    case 'C':
      neckFrontDuck();
      break;
    case 'V':
      neckFrontLift();
      break;
    case '0':
      resetEncoders();
      break;
    default:
      break;
  }
}

void sendEncoderData() {
  // Prepare data
  encoderData.leftPos = left_enc_position;
  encoderData.rightPos = right_enc_position;
  encoderData.timestamp = millis();
  
  // Stop listening and send data
  radio.stopListening();
  bool success = radio.write(&encoderData, sizeof(encoderData));
  radio.startListening();
  
  if (success) {
    Serial.print("Sent: L=");
    Serial.print(encoderData.leftPos);
    Serial.print(" R=");
    Serial.println(encoderData.rightPos);
  } else {
    Serial.println("Transmission failed");
  }
}

// Motor control functions
void moveFrontForward() {
  digitalWrite(front_left_pos, HIGH);
  digitalWrite(front_left_neg, LOW);
  analogWrite(front_left_pwm, motor_speed);
  
  digitalWrite(front_right_pos, HIGH);
  digitalWrite(front_right_neg, LOW);
  analogWrite(front_right_pwm, motor_speed);
  
  Serial.println("Forward");
}

void moveFrontBackward() {
  digitalWrite(front_left_pos, LOW);
  digitalWrite(front_left_neg, HIGH);
  analogWrite(front_left_pwm, motor_speed);
  
  digitalWrite(front_right_pos, LOW);
  digitalWrite(front_right_neg, HIGH);
  analogWrite(front_right_pwm, motor_speed);
  
  Serial.println("Backward");
}

void moveFrontRight() {
  digitalWrite(front_left_pos, HIGH);
  digitalWrite(front_left_neg, LOW);
  analogWrite(front_left_pwm, motor_speed);
  
  digitalWrite(front_right_pos, LOW);
  digitalWrite(front_right_neg, HIGH);
  analogWrite(front_right_pwm, motor_speed);
  
  Serial.println("Right");
}

void moveFrontLeft() {
  digitalWrite(front_left_pos, LOW);
  digitalWrite(front_left_neg, HIGH);
  analogWrite(front_left_pwm, motor_speed);
  
  digitalWrite(front_right_pos, HIGH);
  digitalWrite(front_right_neg, LOW);
  analogWrite(front_right_pwm, motor_speed);
  
  Serial.println("Left");
}

void stopAllMotors() {
  digitalWrite(front_left_pos, LOW);
  digitalWrite(front_left_neg, LOW);
  analogWrite(front_left_pwm, 0);
  
  digitalWrite(front_right_pos, LOW);
  digitalWrite(front_right_neg, LOW);
  analogWrite(front_right_pwm, 0);
  
  Serial.println("Stop");
}

void clampFront() {
  armFrontPosition += arm_steps;
  if (armFrontPosition > 180) armFrontPosition = 180;
  armFrontServo.write(armFrontPosition);
}

void unClampFront() {
  armFrontPosition -= arm_steps;
  if (armFrontPosition < 0) armFrontPosition = 0;
  armFrontServo.write(armFrontPosition);
}

void neckFrontLift() {
  neckFrontPosition += neck_steps;
  if (neckFrontPosition > 180) neckFrontPosition = 180;
  neckFrontServo.write(neckFrontPosition);
}

void neckFrontDuck() {
  neckFrontPosition -= neck_steps;
  if (neckFrontPosition < 0) neckFrontPosition = 0;
  neckFrontServo.write(neckFrontPosition);
}

void resetEncoders() {
  left_enc_position = 0;
  right_enc_position = 0;
  Serial.println("Encoders reset");
}

// Encoder ISRs
void leftEncoderISR() {
  static int lastEncoded = 0;
  int MSB = digitalRead(front_left_sig_a);
  int LSB = digitalRead(front_left_sig_b);
  int encoded = (MSB << 1) | LSB;
  int sum = (lastEncoded << 2) | encoded;
  
  if (sum == 0b1101 || sum == 0b0100 || sum == 0b0010 || sum == 0b1011) {
    left_enc_position++;
  }
  if (sum == 0b1110 || sum == 0b0111 || sum == 0b0001 || sum == 0b1000) {
    left_enc_position--;
  }
  lastEncoded = encoded;
}

void rightEncoderISR() {
  static int lastEncoded = 0;
  int MSB = digitalRead(front_right_sig_a);
  int LSB = digitalRead(front_right_sig_b);
  int encoded = (MSB << 1) | LSB;
  int sum = (lastEncoded << 2) | encoded;
  
  if (sum == 0b1101 || sum == 0b0100 || sum == 0b0010 || sum == 0b1011) {
    right_enc_position++;
  }
  if (sum == 0b1110 || sum == 0b0111 || sum == 0b0001 || sum == 0b1000) {
    right_enc_position--;
  }
  lastEncoded = encoded;
}
