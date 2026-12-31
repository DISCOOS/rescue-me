SELECT log_id,
 CASE
  WHEN name='sms' AND message LIKE 'SMS sent to %' THEN 'SMS accepted'
  WHEN name='sms' AND message LIKE 'Failed to send message to %' THEN 'SMS failed'
  WHEN name='sms' AND message LIKE 'SMS % is delivered' THEN 'SMS delivered'
  WHEN name='trace' AND message LIKE 'Location request % sent to % (%)' THEN 'Location request sent'
  WHEN name='trace' AND message REGEXP '^Missing [0-9]+ (created|updated)[.]$'
       AND COALESCE(context,'') <> '' THEN 'Trace saved'
  WHEN name='trace' AND message LIKE 'Failed to send %SMS%' AND COALESCE(context,'') <> ''
       THEN 'Trace notification failed'
  WHEN name IN ('trace','location') AND message REGEXP '^Missing [0-9]+ reported position ' THEN 'Position reported'
  WHEN name='location' THEN 'Location review'
  WHEN CONCAT_WS(' ',message,context) REGEXP '[0-9]([ ()+.-]*[0-9]){7}|/l/|missing_mobile|alert_mobile'
       THEN 'Review'
  ELSE 'Unclassified'
 END AS category
FROM logs
