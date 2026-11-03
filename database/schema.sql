-- Smart Stok database
-- Hver tabel gemmer én type data fra stokken.
-- id: et unikt nummer, der tæller op automatisk
-- tidspunkt: sættes automatisk, når en række gemmes


-- Batteriets niveau og spænding
CREATE TABLE battery_status (
    id SERIAL PRIMARY KEY,
    tidspunkt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    procent INTEGER,
    spaending REAL
);

-- Målinger fra afstandssensorerne (HC-SR04 og VL53L0X)
CREATE TABLE sensor_data (
    id SERIAL PRIMARY KEY,
    tidspunkt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    sensor TEXT,
    afstand_cm INTEGER
);

-- Om hver ESP32-enhed er online eller ej
CREATE TABLE device_status (
    id SERIAL PRIMARY KEY,
    tidspunkt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    enhed TEXT,
    online BOOLEAN
);

-- SOS-hændelser med brugerens GPS-position
CREATE TABLE sos_events (
    id SERIAL PRIMARY KEY,
    tidspunkt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    lat REAL,
    lon REAL,
    status TEXT
);

-- Fejl i systemet, og om de er løst
CREATE TABLE error_logs (
    id SERIAL PRIMARY KEY,
    tidspunkt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    komponent TEXT,
    fejlkode TEXT,
    besked TEXT,
    loest BOOLEAN DEFAULT FALSE
);

-- Indstillinger fra Indstillinger-siden, f.eks. "afstand" = "100"
CREATE TABLE config_settings (
    navn TEXT PRIMARY KEY,
    vaerdi TEXT
);


SET client_encoding = 'UTF8';