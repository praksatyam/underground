#include <Servo.h>

// Front Left Motor
const int front_left_pos = 30;
const int front_left_neg = 31;
const int front_left_pwm = 9;
const int front_left_sig_a = 2;
const int front_left_sig_b = 3;
int left_motor_speed = 200;
volatile long left_enc_position = 0;
volatile long last_left_enc_position = 0;
int left_current_motor_state = 0; // 0=stopped, 1=forward, -1=backward

// Front Right Motor
const int front_right_pos = 32;
const int front_right_neg = 33;
const int front_right_pwm = 10;
const int front_right_sig_a = 19;
const int front_right_sig_b = 18;
int right_motor_speed = 200;
volatile long right_enc_position = 0;
volatile long last_right_enc_position = 0;
int right_current_motor_state = 0; // 0=stopped, 1=forward, -1=backward

// Back Left Motor
const int back_left_pos = 34;
const int back_left_neg = 35;
const int back_left_pwm = 11;

// Back Right Motor
const int back_right_pos = 36;
const int back_right_neg = 37;
const int back_right_pwm = 12;

// Neck Servos
int neck_steps = 5;
const int neck_front_pwm = 5;
const int neck_back_pwm = 6;
Servo neckFrontServo;
Servo neckBackServo;
int neckFrontPosition = 90; // Starting at neutral
int neckBackPosition = 90;  // Starting at neutral

// Arm Servos
int arm_steps = 5;
const int arm_front_pwm = 4;
const int arm_back_pwm = 7;
Servo armFrontServo;
Servo armBackServo;
int armFrontPosition = 90;  // Starting at neutral
int armBackPosition = 90;   // Starting at neutral

// Timing for display updates
unsigned long lastDisplayTime = 0;
const unsigned long displayInterval = 200; // Update display every 200ms

void setup() {
  Serial.begin(115200);
  
  // Wait for serial to be ready
  while (!Serial) {
    ; // Wait for serial port to connect
  }
  
  Serial.println("========================================");
  Serial.println("  MULTI-MOTOR ROBOT CONTROL");
  Serial.println("========================================");
  Serial.println("Front Motors: W(Fwd) S(Back) A(Left) D(Right)");
  Serial.println("Back Motors:  I(Fwd) K(Back) J(Left) L(Right)");
  Serial.println("Front Arm:    E(Clamp) R(Unclamp)");
  Serial.println("Back Arm:     O(Clamp) P(Unclamp)");
  Serial.println("Front Neck:   X(Lift) C(Duck)");
  Serial.println("Back Neck:    N(Lift) M(Duck)");
  Serial.println("System:       1(Stop All) 2(Reset Encoders)");
  Serial.println("========================================");
  Serial.println();
  
  // Setup front left motor pins
  pinMode(front_left_pos, OUTPUT);
  pinMode(front_left_neg, OUTPUT);
  pinMode(front_left_pwm, OUTPUT);
  
  // Setup front right motor pins
  pinMode(front_right_pos, OUTPUT);
  pinMode(front_right_neg, OUTPUT);
  pinMode(front_right_pwm, OUTPUT);
  
  // Setup back left motor pins
  pinMode(back_left_pos, OUTPUT);
  pinMode(back_left_neg, OUTPUT);
  pinMode(back_left_pwm, OUTPUT);
  
  // Setup back right motor pins
  pinMode(back_right_pos, OUTPUT);
  pinMode(back_right_neg, OUTPUT);
  pinMode(back_right_pwm, OUTPUT);
  
  // Setup encoder pins
  pinMode(front_left_sig_a, INPUT_PULLUP);
  pinMode(front_left_sig_b, INPUT_PULLUP);
  pinMode(front_right_sig_a, INPUT_PULLUP);
  pinMode(front_right_sig_b, INPUT_PULLUP);
  
  // Attach interrupts for encoders
  attachInterrupt(digitalPinToInterrupt(front_left_sig_a), leftEncoderISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(front_left_sig_b), leftEncoderISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(front_right_sig_a), rightEncoderISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(front_right_sig_b), rightEncoderISR, CHANGE);
  
  // Attach servos
  neckFrontServo.attach(neck_front_pwm);
  neckBackServo.attach(neck_back_pwm);
  armFrontServo.attach(arm_front_pwm);
  armBackServo.attach(arm_back_pwm);
  
  // Initialize servos to neutral position
  neckFrontServo.write(neckFrontPosition);
  neckBackServo.write(neckBackPosition);
  armFrontServo.write(armFrontPosition);
  armBackServo.write(armBackPosition);
  
  // Initialize all motors to stopped
  stopAllMovement();
  
  Serial.println("System ready! Waiting for commands...");
  Serial.println();
}

void loop() {
  // Check for serial commands
  if (Serial.available() > 0) {
    char command = Serial.read();
    processCommand(command);
  }
  
  // Display encoder readings periodically
  unsigned long currentTime = millis();
  if (currentTime - lastDisplayTime >= displayInterval) {
    displayStatus();
    lastDisplayTime = currentTime;
  }
}

void processCommand(char command) {
  // Convert to uppercase
  if (command >= 'a' && command <= 'z') {
    command = command - 32;
  }
  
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
      
    case 'I':
      moveBackForward();
      break;
      
    case 'K':
      moveBackBackward();
      break;
      
    case 'L':
      moveBackRight();
      break;
      
    case 'J':
      moveBackLeft();
      break;
      
    case 'E':
      clampFront();
      break;
      
    case 'R':
      unClampFront();
      break;
      
    case 'O':
      clampBack();
      break;
      
    case 'P':
      unClampBack();
      break;
      
    case 'X':
      neckFrontLift();
      break;
      
    case 'C':
      neckFrontDuck();
      break;
      
    case 'N':
      neckBackLift();
      break;
      
    case 'M':
      neckBackDuck();
      break;
      
    case '1':
      stopAllMovement();
      break;
      
    case '2':
      resetEncoders();
      break;
      
    default:
      // Ignore other characters
      break;
  }
}

// ============================================
// FRONT MOTOR CONTROL FUNCTIONS
// ============================================

void moveFrontForward() {
  // Left motor forward
  digitalWrite(front_left_pos, HIGH);
  digitalWrite(front_left_neg, LOW);
  analogWrite(front_left_pwm, left_motor_speed);
  left_current_motor_state = 1;
  
  // Right motor forward
  digitalWrite(front_right_pos, HIGH);
  digitalWrite(front_right_neg, LOW);
  analogWrite(front_right_pwm, right_motor_speed);
  right_current_motor_state = 1;
  
  Serial.println(">>> FRONT MOTORS: FORWARD");
}

void moveFrontBackward() {
  // Left motor backward
  digitalWrite(front_left_pos, LOW);
  digitalWrite(front_left_neg, HIGH);
  analogWrite(front_left_pwm, left_motor_speed);
  left_current_motor_state = -1;
  
  // Right motor backward
  digitalWrite(front_right_pos, LOW);
  digitalWrite(front_right_neg, HIGH);
  analogWrite(front_right_pwm, right_motor_speed);
  right_current_motor_state = -1;
  
  Serial.println(">>> FRONT MOTORS: BACKWARD");
}

void moveFrontRight() {
  // Left motor forward
  digitalWrite(front_left_pos, HIGH);
  digitalWrite(front_left_neg, LOW);
  analogWrite(front_left_pwm, left_motor_speed);
  left_current_motor_state = 1;
  
  // Right motor backward
  digitalWrite(front_right_pos, LOW);
  digitalWrite(front_right_neg, HIGH);
  analogWrite(front_right_pwm, right_motor_speed);
  right_current_motor_state = -1;
  
  Serial.println(">>> FRONT MOTORS: TURNING RIGHT");
}

void moveFrontLeft() {
  // Left motor backward
  digitalWrite(front_left_pos, LOW);
  digitalWrite(front_left_neg, HIGH);
  analogWrite(front_left_pwm, left_motor_speed);
  left_current_motor_state = -1;
  
  // Right motor forward
  digitalWrite(front_right_pos, HIGH);
  digitalWrite(front_right_neg, LOW);
  analogWrite(front_right_pwm, right_motor_speed);
  right_current_motor_state = 1;
  
  Serial.println(">>> FRONT MOTORS: TURNING LEFT");
}

// ============================================
// BACK MOTOR CONTROL FUNCTIONS
// ============================================

void moveBackForward() {
  // Left motor forward
  digitalWrite(back_left_pos, HIGH);
  digitalWrite(back_left_neg, LOW);
  analogWrite(back_left_pwm, left_motor_speed);
  
  // Right motor forward
  digitalWrite(back_right_pos, HIGH);
  digitalWrite(back_right_neg, LOW);
  analogWrite(back_right_pwm, right_motor_speed);
  
  Serial.println(">>> BACK MOTORS: FORWARD");
}

void moveBackBackward() {
  // Left motor backward
  digitalWrite(back_left_pos, LOW);
  digitalWrite(back_left_neg, HIGH);
  analogWrite(back_left_pwm, left_motor_speed);
  
  // Right motor backward
  digitalWrite(back_right_pos, LOW);
  digitalWrite(back_right_neg, HIGH);
  analogWrite(back_right_pwm, right_motor_speed);
  
  Serial.println(">>> BACK MOTORS: BACKWARD");
}

void moveBackRight() {
  // Left motor forward
  digitalWrite(back_left_pos, HIGH);
  digitalWrite(back_left_neg, LOW);
  analogWrite(back_left_pwm, left_motor_speed);
  
  // Right motor backward
  digitalWrite(back_right_pos, LOW);
  digitalWrite(back_right_neg, HIGH);
  analogWrite(back_right_pwm, right_motor_speed);
  
  Serial.println(">>> BACK MOTORS: TURNING RIGHT");
}

void moveBackLeft() {
  // Left motor backward
  digitalWrite(back_left_pos, LOW);
  digitalWrite(back_left_neg, HIGH);
  analogWrite(back_left_pwm, left_motor_speed);
  
  // Right motor forward
  digitalWrite(back_right_pos, HIGH);
  digitalWrite(back_right_neg, LOW);
  analogWrite(back_right_pwm, right_motor_speed);
  
  Serial.println(">>> BACK MOTORS: TURNING LEFT");
}

// ============================================
// ARM SERVO CONTROL FUNCTIONS
// ============================================

void clampFront() {
  armFrontPosition += arm_steps;
  if (armFrontPosition > 180) armFrontPosition = 180;
  armFrontServo.write(armFrontPosition);
  
  Serial.print(">>> FRONT ARM: CLAMPING (Position: ");
  Serial.print(armFrontPosition);
  Serial.println(")");
}

void unClampFront() {
  armFrontPosition -= arm_steps;
  if (armFrontPosition < 0) armFrontPosition = 0;
  armFrontServo.write(armFrontPosition);
  
  Serial.print(">>> FRONT ARM: UNCLAMPING (Position: ");
  Serial.print(armFrontPosition);
  Serial.println(")");
}

void clampBack() {
  armBackPosition += arm_steps;
  if (armBackPosition > 180) armBackPosition = 180;
  armBackServo.write(armBackPosition);
  
  Serial.print(">>> BACK ARM: CLAMPING (Position: ");
  Serial.print(armBackPosition);
  Serial.println(")");
}

void unClampBack() {
  armBackPosition -= arm_steps;
  if (armBackPosition < 0) armBackPosition = 0;
  armBackServo.write(armBackPosition);
  
  Serial.print(">>> BACK ARM: UNCLAMPING (Position: ");
  Serial.print(armBackPosition);
  Serial.println(")");
}

// ============================================
// NECK SERVO CONTROL FUNCTIONS
// ============================================

void neckFrontLift() {
  neckFrontPosition += neck_steps;
  if (neckFrontPosition > 180) neckFrontPosition = 180;
  neckFrontServo.write(neckFrontPosition);
  
  Serial.print(">>> FRONT NECK: LIFTING (Position: ");
  Serial.print(neckFrontPosition);
  Serial.println(")");
}

void neckFrontDuck() {
  neckFrontPosition -= neck_steps;
  if (neckFrontPosition < 0) neckFrontPosition = 0;
  neckFrontServo.write(neckFrontPosition);
  
  Serial.print(">>> FRONT NECK: DUCKING (Position: ");
  Serial.print(neckFrontPosition);
  Serial.println(")");
}

void neckBackLift() {
  neckBackPosition += neck_steps;
  if (neckBackPosition > 180) neckBackPosition = 180;
  neckBackServo.write(neckBackPosition);
  
  Serial.print(">>> BACK NECK: LIFTING (Position: ");
  Serial.print(neckBackPosition);
  Serial.println(")");
}

void neckBackDuck() {
  neckBackPosition -= neck_steps;
  if (neckBackPosition < 0) neckBackPosition = 0;
  neckBackServo.write(neckBackPosition);
  
  Serial.print(">>> BACK NECK: DUCKING (Position: ");
  Serial.print(neckBackPosition);
  Serial.println(")");
}

// ============================================
// SYSTEM CONTROL FUNCTIONS
// ============================================

void stopAllMovement() {
  // Stop front left motor
  digitalWrite(front_left_pos, LOW);
  digitalWrite(front_left_neg, LOW);
  analogWrite(front_left_pwm, 0);
  left_current_motor_state = 0;
  
  // Stop front right motor
  digitalWrite(front_right_pos, LOW);
  digitalWrite(front_right_neg, LOW);
  analogWrite(front_right_pwm, 0);
  right_current_motor_state = 0;
  
  // Stop back left motor
  digitalWrite(back_left_pos, LOW);
  digitalWrite(back_left_neg, LOW);
  analogWrite(back_left_pwm, 0);
  
  // Stop back right motor
  digitalWrite(back_right_pos, LOW);
  digitalWrite(back_right_neg, LOW);
  analogWrite(back_right_pwm, 0);
  
  Serial.println(">>> ALL MOTORS STOPPED");
}

void resetEncoders() {
  left_enc_position = 0;
  last_left_enc_position = 0;
  right_enc_position = 0;
  last_right_enc_position = 0;
  
  Serial.println(">>> ENCODERS RESET TO 0");
}

// ============================================
// DISPLAY FUNCTIONS
// ============================================

void displayStatus() {
  long currentLeftPos = left_enc_position;
  long leftVelocity = currentLeftPos - last_left_enc_position;
  last_left_enc_position = currentLeftPos;
  
  long currentRightPos = right_enc_position;
  long rightVelocity = currentRightPos - last_right_enc_position;
  last_right_enc_position = currentRightPos;
  
  // Only display if something interesting is happening
  if (left_current_motor_state != 0 || right_current_motor_state != 0 || 
      leftVelocity != 0 || rightVelocity != 0) {
    Serial.print("L_Pos: ");
    Serial.print(currentLeftPos);
    Serial.print("\tL_Vel: ");
    Serial.print(leftVelocity);
    Serial.print("\tR_Pos: ");
    Serial.print(currentRightPos);
    Serial.print("\tR_Vel: ");
    Serial.print(rightVelocity);
    
    Serial.print("\tL_Motor: ");
    if (left_current_motor_state == 1) {
      Serial.print("FWD");
    } else if (left_current_motor_state == -1) {
      Serial.print("BWD");
    } else {
      Serial.print("OFF");
    }
    
    Serial.print("\tR_Motor: ");
    if (right_current_motor_state == 1) {
      Serial.println("FWD");
    } else if (right_current_motor_state == -1) {
      Serial.println("BWD");
    } else {
      Serial.println("OFF");
    }
  }
}

// ============================================
// ENCODER INTERRUPT SERVICE ROUTINES
// ============================================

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
