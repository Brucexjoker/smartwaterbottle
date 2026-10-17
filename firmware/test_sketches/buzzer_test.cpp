// Active buzzer test: 10 s on, 10 s off, forever. Not part of the bottle firmware.
//
// Wiring (buzzer through an NPN transistor):
//   GPIO2 -> 1 kOhm -> transistor base
//   transistor emitter -> GND
//   buzzer (+, the long leg) to 3V3, buzzer (-) to the transistor collector
//
// An ACTIVE buzzer beeps by itself when powered, so this just switches it on and off.
// (A passive buzzer would stay silent with this sketch: it needs a tone.)
//
// Run: pio run -e buzzer-test -t upload && pio device monitor -e buzzer-test
#include <Arduino.h>

constexpr uint8_t PIN_BUZZER = 2;
constexpr uint32_t ON_MS = 10000;
constexpr uint32_t OFF_MS = 10000;

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BUZZER, OUTPUT);
  digitalWrite(PIN_BUZZER, LOW);
  delay(1500);  // let the USB serial connect
  Serial.println("\nbuzzer test: GPIO2, 10 s on / 10 s off");
}

void loop() {
  Serial.println("buzzer ON");
  digitalWrite(PIN_BUZZER, HIGH);
  delay(ON_MS);
  Serial.println("buzzer OFF");
  digitalWrite(PIN_BUZZER, LOW);
  delay(OFF_MS);
}
