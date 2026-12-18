# CloudTrail and Athena

CloudTrail writes multi-region management events to a private encrypted audit S3 bucket.
Log validation is enabled. This audits AWS control-plane activity, not browser visits.
Data events and website page-view tracking are not enabled.
Customer form bodies are not deliberately logged.

The existing contacts analytics bucket and Athena query are historical. The new
contact Lambda emits operation/status counters without identity fields. Use the
`Motohaus/contact-operations` CloudWatch Logs Insights query for new traffic. New
submissions go directly to MySQL; the old Athena contact totals will not grow.

Athena workgroup: Terraform output athena_workgroup.
Glue database: moto_analytics. Tables: contacts and cloudtrail.
Saved queries cover daily enquiries and AWS API activity/error counts.
Query results use a separate encrypted S3 bucket and expire after 30 days.
Each query has a 1 GiB scan cap; larger audit queries can hit that cap.

Analyze data in the Athena query editor using workgroup moto-analytics.
