CREATE TABLE daily (
    kind varchar(16), operator_id int, d date,
    no_response int, no_location int, located int, total int,
    PRIMARY KEY(kind,operator_id,d), KEY by_day(d)
);
-- Rebuild only affected reporting dates, including old cases receiving late positions.
CREATE PROCEDURE refresh_day(IN target DATE)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
    START TRANSACTION;
    DELETE FROM pending_day WHERE d=target;
    DELETE FROM daily WHERE d=target;
    INSERT INTO daily
    SELECT o.op_type,o.user_id,target,
        SUM(m.missing_answered IS NULL),
        SUM(m.missing_answered IS NOT NULL AND p.missing_id IS NULL),
        SUM(p.missing_id IS NOT NULL),COUNT(*)
    FROM missing m JOIN operations o USING(op_id)
    LEFT JOIN (SELECT DISTINCT missing_id FROM positions) p USING(missing_id)
    WHERE m.missing_reported>=target AND m.missing_reported<target+INTERVAL 1 DAY
    GROUP BY o.op_type,o.user_id;
    COMMIT;
END;

CREATE TABLE pending_day (d DATE PRIMARY KEY);
CREATE TRIGGER mark_new_case AFTER INSERT ON missing FOR EACH ROW
    INSERT IGNORE INTO pending_day VALUES (DATE(NEW.missing_reported));
CREATE TRIGGER mark_case_change AFTER UPDATE ON missing FOR EACH ROW
BEGIN
    IF NOT (OLD.missing_answered <=> NEW.missing_answered)
        OR OLD.op_id<>NEW.op_id OR OLD.missing_reported<>NEW.missing_reported THEN
        INSERT IGNORE INTO pending_day VALUES (DATE(OLD.missing_reported)),(DATE(NEW.missing_reported));
    END IF;
END;
CREATE TRIGGER mark_position AFTER INSERT ON positions FOR EACH ROW
    INSERT IGNORE INTO pending_day SELECT DATE(missing_reported) FROM missing WHERE missing_id=NEW.missing_id;
