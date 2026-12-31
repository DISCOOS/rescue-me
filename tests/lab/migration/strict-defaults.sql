-- Candidate for fresh target tables before logical data import only.
ALTER TABLE missing
    MODIFY sms_provider VARCHAR(255) NOT NULL DEFAULT '',
    MODIFY sms_provider_ref VARCHAR(255) NOT NULL DEFAULT '',
    MODIFY sms_error VARCHAR(255) NOT NULL DEFAULT '';
ALTER TABLE operations MODIFY op_ref VARCHAR(255) NOT NULL DEFAULT '';
