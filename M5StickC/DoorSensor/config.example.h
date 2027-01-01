#pragma once

// Copy this file to config.h in the same folder and replace every
// value with your own. config.h is gitignored; never commit it.

// Wi-Fi network the M5StickC connects to (2.4 GHz).
#define WIFI_SSID "your-wifi-ssid"
#define WIFI_PASSWORD "your-wifi-password"

// Inserter service address on your LAN / VPN.
#define SERVER_HOST "192.168.1.100"
#define SERVER_PORT 5000

// Shared secret sent in the Authorization header.
// Must match SECRET_TOKEN in the server's .env.
#define SECRET_TOKEN "your-secret-token"
