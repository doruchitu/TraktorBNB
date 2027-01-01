CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS error_codes (
    id          SERIAL PRIMARY KEY,
    marca       VARCHAR NOT NULL,
    tip_utilaj  VARCHAR NOT NULL,
    modele      TEXT[]  NOT NULL,
    unitate     VARCHAR,
    sistem      VARCHAR,
    cod         VARCHAR NOT NULL,
    prioritate  VARCHAR,
    descriere   TEXT    NOT NULL,
    cauza       TEXT,
    efect       TEXT,
    actiune     TEXT,
    referinta   TEXT,
    manual      VARCHAR NOT NULL,
    pagina      INTEGER NOT NULL
);

-- Index simplu, nu UNIQUE: același cod poate apărea la mai multe unități.
CREATE INDEX IF NOT EXISTS ix_error_codes_marca_cod ON error_codes (marca, cod);

CREATE TABLE IF NOT EXISTS manual_chunks (
    id          SERIAL PRIMARY KEY,
    marca       VARCHAR NOT NULL,
    tip_utilaj  VARCHAR NOT NULL,
    modele      TEXT[]  NOT NULL,
    tip         VARCHAR NOT NULL,
    titlu       TEXT,
    text        TEXT    NOT NULL,
    manual      VARCHAR NOT NULL,
    pagina      INTEGER NOT NULL,
    embedding   vector(1024)
);
