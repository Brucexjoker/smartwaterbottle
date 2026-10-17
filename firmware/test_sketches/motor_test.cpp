// Vibration motor test: 10 s on, 10 s off, forever. Not part of the bottle firmware.
//
// Wiring (motor through an NPN transistor, never straight from the pin):
//   GPIO13 -> 1 kOhm -> transistor base
//   transistor emitter -> GND
//   motor between 3V3 and the transistor collector
//   diode across the motor: cathode to 3V3, anode to the collector
//
// Run: pio run -e motor-test -t upload && pio device monitor -e motor-test
#include <Arduino.h>

constexpr uint8_t PIN_MOTOR = 13;
constexpr uint32_t ON_MS = 10000;
constexpr uint32_t OFF_MS = 10000;

void setup() {
  Serial.begin(115200);
  pinMode(PIN_MOTOR, OUTPUT);
  digitalWrite(PIN_MOTOR, LOW);
  delay(1500);  // let the USB serial connect
  Serial.println("\nmotor test: GPIO13, 10 s on / 10 s off");
}

void loop() {
  Serial.println("motor ON");
  digitalWrite(PIN_MOTOR, HIGH);
  delay(ON_MS);
  Serial.println("motor OFF");
  digitalWrite(PIN_MOTOR, LOW);
  delay(OFF_MS);
}
