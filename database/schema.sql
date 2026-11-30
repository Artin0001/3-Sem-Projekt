CREATE TABLE battery_status (
    id SERIAL PRIMARY KEY,
    tidspunkt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    procent INTEGER,
    spaending REAL
);

CREATE TABLE sensor_data (
    id SERIAL PRIMARY KEY,
    tidspunkt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    sensor TEXT,
    afstand_cm INTEGER
);

CREATE TABLE device_status (
    id SERIAL PRIMARY KEY,
    tidspunkt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    enhed TEXT,
    online BOOLEAN
);

CREATE TABLE sos_events (
    id SERIAL PRIMARY KEY,
    tidspunkt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    lat REAL,
    lon REAL,
    status TEXT
);

CREATE TABLE error_logs (
    id SERIAL PRIMARY KEY,
    tidspunkt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    komponent TEXT,
    fejlkode TEXT,
    besked TEXT,
    loest BOOLEAN DEFAULT FALSE
);

CREATE TABLE config_settings (
    navn TEXT PRIMARY KEY,
    vaerdi TEXT
);

CREATE TABLE vedligehold (
    id SERIAL PRIMARY KEY,
    tidspunkt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    beskrivelse TEXT
);

CREATE OR REPLACE PROCEDURE marker_fejl_loest(fejl_id INTEGER)
LANGUAGE SQL
AS $$
    UPDATE error_logs SET loest = TRUE WHERE id = fejl_id;
$$;

SET client_encoding = 'UTF8';