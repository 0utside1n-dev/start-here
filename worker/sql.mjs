// Single-statement atomic compare-and-append; do not use a JS-only revision check.
export const BASE_SQL = `
INSERT INTO registry_events(sequence, op_id, operation, state)
SELECT 0, '__base__', '{}', ?
WHERE NOT EXISTS (SELECT 1 FROM registry_events)
`;
export const APPEND_SQL = `
INSERT INTO registry_events(sequence, op_id, operation, state)
SELECT ?, ?, ?, ?
WHERE (SELECT MAX(sequence) FROM registry_events) = ?
AND NOT EXISTS (SELECT 1 FROM registry_events WHERE op_id = ?)
`;
export const TIP_SQL = "SELECT sequence, state FROM registry_events ORDER BY sequence DESC LIMIT 1";
export const RECEIPT_SQL = "SELECT sequence, op_id, operation, state FROM registry_events WHERE op_id = ?";
export const EVENT_SQL = "SELECT sequence, op_id, operation, state FROM registry_events WHERE sequence = ?";
