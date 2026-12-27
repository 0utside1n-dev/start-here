-- One small workspace per isolated D1 database. Sequence zero is the base.
CREATE TABLE registry_events (
  sequence INTEGER PRIMARY KEY CHECK (sequence >= 0 AND sequence <= ((1 << 53) - 1)),
  op_id TEXT NOT NULL UNIQUE,
  operation TEXT NOT NULL CHECK (json_valid(operation) AND length(CAST(operation AS BLOB)) <= 65536),
  state TEXT NOT NULL CHECK (json_valid(state) AND length(CAST(state AS BLOB)) <= 262144),
  CHECK ((sequence = 0 AND op_id = '__base__') OR (sequence > 0 AND op_id != '__base__'))
);
CREATE TRIGGER registry_events_no_update BEFORE UPDATE ON registry_events
BEGIN
  SELECT RAISE(ABORT, 'Registry history is append-only');
END;
CREATE TRIGGER registry_events_no_delete BEFORE DELETE ON registry_events
BEGIN
  SELECT RAISE(ABORT, 'Registry history is append-only');
END;
