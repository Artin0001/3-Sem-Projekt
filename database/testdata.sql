-- Testdata til Smart Stok, så siderne har noget at vise

-- Batterimålinger
INSERT INTO battery_status (procent, spaending) VALUES (88, 4.0);
INSERT INTO battery_status (procent, spaending) VALUES (85, 3.95);
INSERT INTO battery_status (procent, spaending) VALUES (82, 3.9);

-- Sensormålinger
INSERT INTO sensor_data (sensor, afstand_cm) VALUES ('HC-SR04', 120);
INSERT INTO sensor_data (sensor, afstand_cm) VALUES ('HC-SR04', 75);
INSERT INTO sensor_data (sensor, afstand_cm) VALUES ('VL53L0X', 30);

-- Status for de fire ESP32-enheder
INSERT INTO device_status (enhed, online) VALUES ('ESP32 #1 - Sensorenhed', TRUE);
INSERT INTO device_status (enhed, online) VALUES ('ESP32 #2 - GPS og SOS', TRUE);
INSERT INTO device_status (enhed, online) VALUES ('ESP32 #3 - Vibration og buzzer', TRUE);
INSERT INTO device_status (enhed, online) VALUES ('ESP32 #4 - Støttefod', FALSE);

-- SOS-hændelser
INSERT INTO sos_events (lat, lon, status) VALUES (55.6833, 12.5713, 'Løst');
INSERT INTO sos_events (lat, lon, status) VALUES (55.6840, 12.5705, 'Falsk alarm');

-- Fejl
INSERT INTO error_logs (komponent, fejlkode, besked, loest) VALUES ('Bluetooth', 'E-204', 'Forbindelse tabt', FALSE);
INSERT INTO error_logs (komponent, fejlkode, besked, loest) VALUES ('GPS', 'E-110', 'Intet signal', FALSE);
INSERT INTO error_logs (komponent, fejlkode, besked, loest) VALUES ('Batteri', 'W-031', 'Lavt batteri', TRUE);

-- Indstillinger fra Indstillinger-siden
INSERT INTO config_settings (navn, vaerdi) VALUES ('afstand', '100');
INSERT INTO config_settings (navn, vaerdi) VALUES ('vibration', 'Til');
INSERT INTO config_settings (navn, vaerdi) VALUES ('buzzer', 'Til');
INSERT INTO config_settings (navn, vaerdi) VALUES ('styrke', 'Mellem');
INSERT INTO config_settings (navn, vaerdi) VALUES ('fold', 'Til');
INSERT INTO config_settings (navn, vaerdi) VALUES ('navn', 'Mor');
INSERT INTO config_settings (navn, vaerdi) VALUES ('email', 'mor@eksempel.dk');


SET client_encoding = 'UTF8';