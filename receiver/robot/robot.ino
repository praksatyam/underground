#include <Servo.h>

#include <SPI.h>
#include <nRF24L01.h>
#include <RF24.h>
#include <Servo.h>

RF24 radio(9, 10);
Servo myServo;

// Motor 1 pins
const int motor1Pos = 2;
const int motor1Neg = 4;
const int motor1PWM = 5;

// Motor 2 pins
const int motor2Pos = 7;
const int motor2Neg = 8;
const int motor2PWM = 6;

// Servo pin
const int servoPin = 3;

const int motorSpeed = 200;

// Servo position
int servoPos = 90; // Start at center
const int servoStep = 4; // Degrees to move per command

const byte addresses[][6] = {"02001", "02002"};

void setup() {
  Serial.begin(115200);
  Serial.println("Starting robot...");
  
  // Setup motor pins
  pinMode(motor1Pos, OUTPUT);
  pinMode(motor1Neg, OUTPUT);
  pinMode(motor1PWM, OUTPUT);
  pinMode(motor2Pos, OUTPUT);
  pinMode(motor2Neg, OUTPUT);
  pinMode(motor2PWM, OUTPUT);
  
  // Initialize motors to stopped
  stopMotors();
  
  // Setup servo
  myServo.attach(servoPin);
  myServo.write(servoPos);
  
  // Setup radio
  radio.begin();
  radio.openWritingPipe(addresses[1]);     
  radio.openReadingPipe(1, addresses[0]);   
  radio.setPALevel(RF24_PA_MIN);   
  radio.setChannel(108);
  radio.setDataRate(RF24_250KBPS);
  radio.startListening();
  
  Serial.println("Robot ready!");
}

void loop() {  
  radio.startListening();                  
  if (radio.available()) {
    char command = 0;      
    radio.read(&command, sizeof(command));
    
    Serial.print("Received command: ");
    Serial.println(command);
    
    if (command == 'M') {
      radio.stopListening();       
      delay(5);                       
      const float dummy_measurement = 10.0;
      bool ok = radio.write(&dummy_measurement, sizeof(dummy_measurement));
      delay(10);
      radio.startListening();
    }
    // W: Motor 1 positive, Motor 2 negative (forward)
    else if (command == 'W') {
      moveForward();
    }
    // S: Motor 1 negative, Motor 2 positive (backward)
    else if (command == 'S') {
      moveBackward();
    }
    // D: Servo positive (turn right)
    else if (command == 'D') {
      turnServoRight();
    }
    // A: Servo negative (turn left)
    else if (command == 'A') {
      turnServoLeft();
    }
    // X: Stop motors
    else if (command == 'X') {
      stopMotors();
    }
  }
}

void moveForward() {
  // Motor 1: Positive direction
  digitalWrite(motor1Pos, HIGH);
  digitalWrite(motor1Neg, LOW);
  analogWrite(motor1PWM, motorSpeed);
  
  // Motor 2: Negative direction
  digitalWrite(motor2Pos, LOW);
  digitalWrite(motor2Neg, HIGH);
  analogWrite(motor2PWM, motorSpeed);
  
  Serial.println("Moving forward");
}

void moveBackward() {
  // Motor 1: Negative direction
  digitalWrite(motor1Pos, LOW);
  digitalWrite(motor1Neg, HIGH);
  analogWrite(motor1PWM, motorSpeed);
  
  // Motor 2: Positive direction
  digitalWrite(motor2Pos, HIGH);
  digitalWrite(motor2Neg, LOW);
  analogWrite(motor2PWM, motorSpeed);
  
  Serial.println("Moving backward");
}

void stopMotors() {
  digitalWrite(motor1Pos, LOW);
  digitalWrite(motor1Neg, LOW);
  analogWrite(motor1PWM, 0);
  
  digitalWrite(motor2Pos, LOW);
  digitalWrite(motor2Neg, LOW);
  analogWrite(motor2PWM, 0);
  
  Serial.println("Motors stopped");
}

void turnServoRight() {
  servoPos += servoStep;
  if (servoPos > 180) servoPos = 180;
  myServo.write(servoPos);
  Serial.print("Servo right: ");
  Serial.println(servoPos);
}

void turnServoLeft() {
  servoPos -= servoStep;
  if (servoPos < 0) servoPos = 0;
  myServo.write(servoPos);
  Serial.print("Servo left: ");
  Serial.println(servoPos);
}
