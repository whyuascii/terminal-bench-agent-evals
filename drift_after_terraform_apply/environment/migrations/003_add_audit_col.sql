-- Add audit timestamp column for compliance tracking
-- Required by the background worker to record processing time

ALTER TABLE orders ADD COLUMN audit_timestamp TIMESTAMP;
