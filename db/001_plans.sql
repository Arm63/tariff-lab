-- Fictional workshop bundles. All fees are integer Armenian drams.
CREATE TABLE plans (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    name_hy TEXT NOT NULL,
    price_amd INTEGER NOT NULL CHECK (price_amd > 0),
    data_gb INTEGER NOT NULL CHECK (data_gb > 0),
    minutes INTEGER NOT NULL CHECK (minutes >= 0),
    roaming_gb INTEGER NOT NULL CHECK (roaming_gb >= 0)
);

INSERT INTO plans VALUES
  ('garni',   'Garni',   'Գառնի',   1900, 10,  300, 0),
  ('sevan',   'Sevan',   'Սևան',    3500, 30,  800, 1),
  ('aragats', 'Aragats', 'Արագած',  5900, 60, 1500, 5);
