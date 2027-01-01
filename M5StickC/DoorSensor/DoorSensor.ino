// DoorObserver: M5StickC refrigerator-door sensor sketch.
//
// Reads a magnetic sensor on the refrigerator door via GPIO26 (INPUT_PULLUP; LOW = closed)
// and POSTs "OPEN" / "CLOSE" to the Inserter service whenever the
// state changes.
//
// Setup: copy config.example.h to config.h in this folder and fill in
// your own Wi-Fi credentials, server address, and shared secret.
// config.h is gitignored; never commit it.

#include <ArduinoHttpClient.h>
#include <M5StickC.h>
#include <WiFi.h>

#include "config.h"

const int doorPin = 26;

bool wasClosed = true;

void setup() {
    M5.begin();
    M5.Lcd.setRotation(1);
    pinMode(doorPin, INPUT_PULLUP);
    connectWiFi();
    ResetScreen();
    M5.Lcd.print("Connected to WiFi");
    M5.Lcd.setTextSize(4);
}

void loop() {
    bool isClosed = readDoorClosed();
    if (isClosed != wasClosed) {
        wasClosed = isClosed;
        ResetScreen();
        M5.Lcd.println(isClosed ? "close" : "open");
        Serial.println(isClosed ? "close" : "open");
        sendStatus(isClosed);
    }
    delay(1000);
}

// Read the pin twice with a short gap so a bouncing contact
// does not send spurious OPEN/CLOSE events.
bool readDoorClosed() {
    bool first = digitalRead(doorPin) == LOW;
    delay(50);
    bool second = digitalRead(doorPin) == LOW;
    return first && second;
}

void connectWiFi() {
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    M5.Lcd.print("Connecting to WiFi");
    while (WiFi.status() != WL_CONNECTED) {
        delay(1000);
        M5.Lcd.print(".");
    }
}

// If the connection dropped (router reboot etc.), reconnect
// before trying to send, instead of silently losing the event.
bool ensureWiFi() {
    if (WiFi.status() == WL_CONNECTED) {
        return true;
    }
    WiFi.disconnect();
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    for (int i = 0; i < 20 && WiFi.status() != WL_CONNECTED; i++) {
        delay(500);
    }
    return WiFi.status() == WL_CONNECTED;
}

void ResetScreen() {
    M5.Lcd.fillScreen(BLACK);
    M5.Lcd.setCursor(0, 0);
}

void sendStatus(bool close) {
    if (!ensureWiFi()) {
        Serial.println("WiFi not connected; event not sent");
        return;
    }
    WiFiClient client;
    HttpClient http(client, SERVER_HOST, SERVER_PORT);
    http.beginRequest();
    http.setHttpResponseTimeout(2000);
    http.post("/insert");
    http.sendHeader("Content-Type", "text/plain");
    http.sendHeader("Content-Length", close ? 5 : 4);
    http.sendHeader("Authorization", SECRET_TOKEN);
    http.beginBody();
    http.print(close ? "CLOSE" : "OPEN");
    http.endRequest();

    int statusCode = http.responseStatusCode();
    String response = http.responseBody();
    Serial.print("HTTP ");
    Serial.print(statusCode);
    Serial.print(": ");
    Serial.println(response);
}
