CREATE INDEX by_reported ON missing(missing_reported);
CREATE TABLE daily (
    kind varchar(16), operator_id int, d date,
    no_response int, no_location int, located int, total int,
    PRIMARY KEY(kind,operator_id,d), KEY by_day(d)
);
-- Rebuild only affected reporting dates, including old cases receiving late positions.
CREATE PROCEDURE refresh_day(IN target DATE)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
    -- Avoid locking source rows while a position writer waits on the queue.
    SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
    START TRANSACTION;
    DELETE FROM pending_day WHERE d=target;
    DELETE FROM daily WHERE d=target;
    INSERT INTO daily
    SELECT o.op_type,o.user_id,target,
        SUM(m.missing_answered IS NULL),
        SUM(m.missing_answered IS NOT NULL AND NOT EXISTS (SELECT 1 FROM positions p WHERE p.missing_id=m.missing_id)),
        SUM(EXISTS (SELECT 1 FROM positions p WHERE p.missing_id=m.missing_id)),COUNT(*)
    FROM missing m JOIN operations o USING(op_id)
    WHERE m.missing_reported>=target AND m.missing_reported<target+INTERVAL 1 DAY
    GROUP BY o.op_type,o.user_id;
    COMMIT;
END;

CREATE TABLE pending_day (event_id BIGINT AUTO_INCREMENT PRIMARY KEY, d DATE NOT NULL, KEY (d));
CREATE TRIGGER mark_new_case AFTER INSERT ON missing FOR EACH ROW
    INSERT INTO pending_day(d) VALUES (DATE(NEW.missing_reported));
CREATE TRIGGER mark_case_change AFTER UPDATE ON missing FOR EACH ROW
BEGIN
    IF NOT (OLD.missing_answered <=> NEW.missing_answered)
        OR OLD.op_id<>NEW.op_id OR OLD.missing_reported<>NEW.missing_reported THEN
        INSERT INTO pending_day(d) VALUES (DATE(OLD.missing_reported)),(DATE(NEW.missing_reported));
    END IF;
END;
CREATE TRIGGER mark_position AFTER INSERT ON positions FOR EACH ROW
    INSERT INTO pending_day(d) SELECT DATE(missing_reported) FROM missing WHERE missing_id=NEW.missing_id;
