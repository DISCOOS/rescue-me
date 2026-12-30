INSERT INTO users(user_id,name,email,mobile_country,mobile,state) VALUES(7,'Operatør','demo@example.invalid','NO','00000001','active');
INSERT INTO operations(op_id,user_id,op_type,op_name,alert_mobile_country,alert_mobile,op_ref,op_comments) VALUES(21,7,'exercise','Øvelse','NO','00000001','CASE-21','');
INSERT INTO missing(missing_id,op_id,missing_name,missing_mobile_country,missing_mobile,missing_locale,sms_text) VALUES(42,21,'Ærlig Øvelse Å','NO','00000000','en_US','Øvelse %LINK%');
INSERT INTO modules(user_id,type,impl,config) VALUES(7,'RescueMe\\SMS\\Provider','RescueMe\\SMS\\Drill','[]');
