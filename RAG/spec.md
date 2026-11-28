# DOC_START | doc_id: STTM-FIN-104 | doc_type: STTM | sector: FinOps
## Source-to-Target Mapping: Core Revenue & Multi-Currency Settlement Ledger (v4.2)
**Owner:** Financial Data Engineering  
**Last Updated:** 2026-09-14  
**Target Table:** `prod_dw.gold_fin_rev_ledger`  
**Upstream Source:** Kafka Topic `kafka.prod.payments.settlement.v2` (Avro Schema v2.14)  

### 1. Overview & Ingestion Cadence
This Source-to-Target Mapping (STTM) governs the transformation, currency normalization, and deduplication of raw payment settlement events into the enterprise gold revenue ledger. Ingestion executes via Databricks Structured Streaming using a 15-minute micro-batch trigger (`Trigger.ProcessingTime("15 minutes")`). End-to-end ingestion latency from Kafka broker commit timestamp (`kafka_ingest_ts`) to Delta table visibility (`gold_commit_ts`) must not exceed 20 minutes during peak global settlement windows (00:00–04:00 UTC and 13:00–16:00 UTC).

### 2. Watermarking & Late-Arriving Event Policy
Acquiring banks occasionally transmit batch settlement confirmations up to 48 hours after authorization. The streaming pipeline maintains a 72-hour event-time watermark on `payload.settlement_timestamp` backed by a RocksDB state store. Events arriving within the 72-hour watermark window execute an idempotent `MERGE INTO` operation keyed on `clear(transaction_uuid, settlement_sequence_num)`. Events arriving after the 72-hour watermark are not dropped; instead, they are routed to `prod_dw.silver_fin_late_settlements` for manual reconciliation by the Treasury Operations team during the monthly close cycle.

### 3. Field-Level Transformation Rules
* **`transaction_uuid` (STRING, NOT NULL, PK):** Direct pass-through from `payload.txn_id`. Must conform strictly to RFC 4122 UUIDv4 formatting (`^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$`). Records with null, empty, or malformed UUID strings are rejected to `prod_dw.quarantine_fin_events` with rejection code `REJ-FIN-101`.
* **`settlement_sequence_num` (INT, NOT NULL, PK):** Mapped from `payload.seq_id`. Must be a positive integer greater than or equal to 1. Zero or negative integers trigger rejection code `REJ-FIN-102`.
* **`merchant_account_id` (STRING, NOT NULL):** Trimmed and uppercased string from `payload.merchant_id`. Must pass a left-semi lookup against active merchants in `prod_dw.dim_merchants`. Unknown merchant identifiers trigger rejection code `REJ-FIN-103`.
* **`original_currency_code` (STRING, NOT NULL):** Three-letter ISO 4217 currency code mapped from `payload.currency`. Lowercase values are normalized to uppercase. Unsupported or deprecated currencies (such as `VEF` or `ZWR`) trigger rejection code `REJ-FIN-104`.
* **`gross_amount_original` (DECIMAL(18,4), NOT NULL):** Computed by casting `payload.amount_minor_units` to `DECIMAL(18,4)` and dividing by $10^d$, where $d$ is the minor-unit exponent from `dim_currency_metadata` (e.g., divide by 100 for `USD` and `EUR`, divide by 1 for `JPY` and `KRW`, divide by 1000 for `KWD` and `BHD`).
* **`fx_rate_applied` (DECIMAL(18,8), NOT NULL):** For `USD` transactions, hardcoded to `1.00000000`. For non-USD transactions, joined against `prod_dw.dim_fx_rates` on `original_currency_code == base_currency` and `DATE(payload.settlement_timestamp) == rate_effective_date` using the European Central Bank (ECB) daily reference fixing rate. If the settlement falls on a weekend or banking holiday, the pipeline applies the most recent preceding business day rate (up to 4 days lookback). Missing FX rates beyond 4 days trigger rejection code `REJ-FIN-105`.
* **`gross_amount_usd` (DECIMAL(18,4), NOT NULL):** Calculated as `ROUND(gross_amount_original * fx_rate_applied, 4)` using `HALF_EVEN` (banker's) rounding to eliminate systematic upward bias across high-volume micro-transactions.
* **`interchange_fee_usd` (DECIMAL(18,4), NOT NULL):** Mapped from `payload.fees.interchange_minor_units`, converted to USD using `fx_rate_applied` and `HALF_EVEN` rounding. Defaults to `0.0000` only when `payload.payment_rail == 'ACH_DIRECT'`. Null interchange fees on card rails (`VISA`, `MASTERCARD`, `AMEX`) trigger rejection code `REJ-FIN-106`.
* **`merchant_category_code` (STRING, NOT NULL):** Four-digit string mapped from `payload.mcc`. Validated against ISO 18245 reference table `dim_mcc_codes`. If null or unrecognized, default to `MCC-9999` (`Unclassified Merchant`) and increment the data quality warning counter `WARN-FIN-012` without quarantining the record.
* **`net_settlement_flag` (BOOLEAN, NOT NULL):** Evaluates to `TRUE` if and only if `payload.status == 'SETTLED'` AND `payload.chargeback_hold == FALSE` AND `payload.sanctions_screening_state == 'CLEARED'`. Otherwise `FALSE`.
* **`record_audit_hash` (STRING, NOT NULL):** Deterministic SHA-256 hash concatenating `transaction_uuid`, `settlement_sequence_num`, `gross_amount_usd`, and `net_settlement_flag` separated by pipe delimiters (`|`) to support downstream financial audit verification.

### 4. Storage Layout, Partitioning & Retention
`prod_dw.gold_fin_rev_ledger` is stored in Delta Lake format with Deletion Vectors and Predictive Optimization enabled. The table is partitioned by `settlement_date` (derived from `DATE(payload.settlement_timestamp)`) and Z-Ordered by `(merchant_account_id, merchant_category_code)`. Hot storage in standard AWS S3 (`us-east-1`) is retained for 730 days (2 years) to support instant analytical queries and chargeback disputes. Partitions older than 730 days are transitioned via automated lifecycle workflows to AWS S3 Glacier Deep Archive for a mandatory 7-year statutory financial retention period.

---

# DOC_START | doc_id: STTM-CRM-218 | doc_type: STTM | sector: CustomerAnalytics
## Source-to-Target Mapping: Unified Customer Identity & Consent Spine (v2.9)
**Owner:** Customer Intelligence & Martech Engineering  
**Last Updated:** 2026-08-22  
**Target Table:** `prod_dw.gold_crm_customer_spine`  
**Upstream Sources:** `prod_dw.silver_web_clickstream`, `prod_dw.silver_mobile_sdk_events`, `prod_dw.silver_pos_transactions`, `prod_dw.silver_consent_preferences`  

### 1. Purpose & Identity Resolution Architecture
The Unified Customer Identity & Consent Spine establishes a golden single-customer view across web, iOS/Android mobile applications, and physical point-of-sale (POS) retail channels. The pipeline runs hourly via Databricks Workflows (`wf_crm_identity_stitch_hourly`) and resolves fragmented anonymous device identifiers into a persistent `unified_customer_id` using a two-stage deterministic-first, probabilistic-second entity resolution graph.

### 2. Deterministic & Probabilistic Matching Rules
1. **Tier-1 Deterministic Match (Confidence Score = 1.00):** Records sharing an exact match on normalized `email_sha256` OR verified E.164 `phone_e164_sha256` OR authenticated `loyalty_member_id` are merged immediately into the oldest existing `unified_customer_id`.
2. **Tier-2 Probabilistic Match (Confidence Score >= 0.88):** Unauthenticated device sessions (`device_advertising_id`) lacking email or phone attributes are evaluated using Fellegi-Sunter probabilistic linkage across `(shipping_postal_code, normalized_last_name_soundex, browser_fingerprint_hash, last_4_pan_token)`. Pairs scoring below `0.88` remain isolated as anonymous profiles (`profile_type = 'ANONYMOUS_DEVICE'`) until a deterministic login event occurs.

### 3. Field-Level Transformation Rules
* **`unified_customer_id` (STRING, PK):** Generated via UUIDv5 using namespace OID `6ba7b810-9dad-11d1-80b4-00c04fd430c8` seeded with the earliest observed primary identity key. Once assigned, a `unified_customer_id` is never recycled.
* **`email_sha256` (STRING, NULLABLE):** Prior to hashing, raw email addresses undergo RFC 5321 canonical normalization: lowercase conversion, whitespace trimming, and removal of `+` sub-address tags and dots for `gmail.com` and `googlemail.com` domains. Malformed email syntax lacking an `@` or valid TLD triggers rejection code `REJ-CRM-201` in the staging table.
* **`consent_marketing_email` (BOOLEAN, NOT NULL):** Derived from `silver_consent_preferences` using strict most-recent-event wins (`ORDER BY consent_event_ts DESC`). Defaults to `FALSE` (opt-out) for all users located in European Economic Area (EEA), UK, or Swiss jurisdictions (`region_code IN ('EEA', 'UK', 'CH')`) unless an explicit double-opt-in timestamp (`double_opt_in_ts`) is present. Missing jurisdiction codes trigger rejection code `REJ-CRM-202`.
* **`consent_cross_device_tracking` (BOOLEAN, NOT NULL):** Evaluates to `TRUE` only when the user has accepted TCF v2.2 Purpose 1 and Purpose 3 cookies or granted iOS App Tracking Transparency (`ATT_STATUS == 'AUTHORIZED'`). When `FALSE`, Tier-2 probabilistic matching is strictly bypassed for that device ID.
* **`gdpr_erasure_state` (STRING, NOT NULL):** Enumerated values: `ACTIVE`, `ERASURE_REQUESTED`, `CRYPTO_SHREDDED`. When a verified Right-to-Be-Forgotten (RTBF) ticket arrives from the OneTrust privacy portal, this field transitions to `ERASURE_REQUESTED` within 15 minutes and must reach `CRYPTO_SHREDDED` within 24 hours.
* **`ltv_tier_code` (STRING, NOT NULL):** Rolling 365-day net spend classification joined from `prod_dw.gold_fin_rev_ledger` (excluding records where `net_settlement_flag == FALSE`). Thresholds: `PLATINUM` (net spend >= $2,500.00 USD), `GOLD` ($750.00 to $2,499.99 USD), `SILVER` ($150.00 to $749.99 USD), and `BRONZE` (less than $150.00 USD).
* **`first_acquisition_channel` (STRING, NOT NULL):** First-touch attribution channel (`PAID_SEARCH`, `ORGANIC_SEARCH`, `DIRECT`, `AFFILIATE`, `RETAIL_POS`, `REFERRAL`) captured from the earliest non-null UTM campaign parameter. Unrecognized UTM sources are mapped to `OTHER_UNATTRIBUTED` and logged under warning `WARN-CRM-209`.

### 4. Slowly Changing Dimension (SCD Type 2) History
Historical changes to `ltv_tier_code`, `consent_marketing_email`, and `primary_country_code` are tracked in a companion history table `prod_dw.gold_crm_customer_spine_hist` using `effective_start_ts`, `effective_end_ts` (default `9999-12-31 23:59:59 UTC`), and `is_current_flag`. Overlapping effective intervals for the same `unified_customer_id` fail the post-merge dbt assertion `assert_no_overlapping_scd2_windows` (`REJ-CRM-204`).

---

# DOC_START | doc_id: DRD-SEC-209 | doc_type: DRD | sector: Security
## Detailed Requirements Document: Zero-Trust Service Mesh, KMS Key Rotation & PII Tokenization (v3.1)
**Owner:** Enterprise Information Security & Privacy Architecture  
**Compliance Scope:** PCI-DSS v4.0, SOC2 Type II, GDPR Article 17 & Article 32  
**Effective Date:** 2026-01-10  

### 1. Zero-Trust Transport & Workload Authentication
All east-west microservice communication across production Kubernetes clusters (`eks-prod-useast1`, `eks-prod-euwest1`) and Databricks compute planes must enforce mutual TLS (`mTLS 1.3`) with TLS_AES_256_GCM_SHA384 cipher suites. Workload identities are issued via SPIFFE/SPIRE and backed by short-lived X.509 SVID certificates with a maximum Time-to-Live (TTL) of 24 hours, automatically rotated at the 12-hour mark by the HashiCorp Vault PKI secrets engine.

Legacy HTTP Basic Authentication, static bearer tokens, and long-lived IAM user access keys were permanently decommissioned on October 15, 2025. Any internal or partner client attempting to authenticate with a static `Authorization` header or expired X.509 certificate is rejected at the Envoy ingress gateway with HTTP status `401 Unauthorized` and internal error code `AUTH-ERR-7741`. Requests originating from unapproved CIDR blocks outside the corporate service mesh perimeter are dropped immediately with HTTP `403 Forbidden` and error code `AUTH-ERR-7749`.

### 2. PII & Cardholder Data (CHD) Tokenization Standards
Raw Personally Identifiable Information (PII) and Cardholder Data (CHD) must never persist unencrypted or untokenized in analytical warehouse storage layers (`bronze`, `silver`, or `gold`). Data ingestion services must intercept and tokenize sensitive attributes in volatile memory prior to any object store or Kafka disk write:
* **Taxpayer, SSN & National Identifiers (`tax_id_raw`):** Must be irreversibly hashed using HMAC-SHA-256 keyed with a 90-day rotating cryptographic pepper stored under AWS KMS key alias `kms-key-prod-pii-04`.
* **Primary Account Numbers (PAN):** Raw 13-to-19-digit payment card numbers must never enter the analytics environment. Edge payment gateways replace raw PANs with format-preserving, Luhn-valid surrogate tokens via the isolated PCI-scoped tokenization vault (`svc-token-vault.pci.internal`) backed by AWS KMS key alias `kms-key-prod-pan-09`. Only the first 6 digits (BIN/IIN) and last 4 digits (`pan_last4`) may remain in cleartext in `gold_fin_rev_ledger` for issuer routing analytics and customer support verification.
* **Direct Contact Attributes (`email_raw`, `phone_raw`, `street_address`):** Encrypted at the column level using deterministic AES-256-SIV per-customer data encryption keys (DEKs) wrapped by customer master key `kms-key-prod-cust-dek-02`.

### 3. Cryptographic Erasure for GDPR Right-to-Be-Forgotten
To honor GDPR Article 17 erasure mandates without rewriting immutable Parquet/Delta files across multi-terabyte historical partitions, the platform implements cryptographic erasure ("crypto-shredding"). Each `unified_customer_id` is assigned an isolated DEK stored in the DynamoDB Key Vault (`prod-cust-dek-store`). Upon receipt of an erasure order, the privacy orchestrator deletes the customer's individual DEK from `prod-cust-dek-store` and purges backups within 24 hours, rendering all historical encrypted PII columns permanently unrecoverable.

### 4. Immutable Audit Logging & Telemetry SLAs
Every `Decrypt`, `GenerateDataKey`, or `Detokenize` API invocation against `kms-key-prod-pii-04`, `kms-key-prod-pan-09`, or `svc-token-vault.pci.internal` must emit a tamper-evident JSON audit log to the centralized Splunk SIEM cluster (`splunk-sec-ingest.internal`) within 5 seconds of execution. Each audit payload must include:
1. `spiffe_id` of the calling workload.
2. `iam_role_arn` and assumed session tag.
3. Approved Jira change or incident ticket ID (`jira_ticket_ref`) for any manual break-glass access.
4. Count of records detokenized in the batch.

Detokenization requests lacking a valid `jira_ticket_ref` during manual interactive sessions are blocked by policy and raise high-severity alert `SEC-ALERT-9012`.

---

# DOC_START | doc_id: DRD-INF-401 | doc_type: DRD | sector: DataEngineering
## Detailed Requirements Document: Enterprise Lakehouse Compute Governance, Tiered Storage & SLA Tiers (v1.8)
**Owner:** Data Platform Architecture  
**Last Updated:** 2026-07-30  
**Scope:** All Production Databricks Workspaces & Unity Catalog Metastores  

### 1. Medallion Architecture & Layer Contracts
All enterprise data pipelines must adhere strictly to the three-tier Medallion pattern managed under Unity Catalog (`prod_dw` catalog):
* **Bronze Layer (`bronze_*`):** Append-only raw ingestion tables preserving exact source payloads alongside technical ingestion metadata (`_ingest_ts`, `_source_topic`, `_kafka_partition`, `_kafka_offset`). Schema evolution is permissive (`mergeSchema = true`), and business transformations are prohibited.
* **Silver Layer (`silver_*`):** Cleansed, deduplicated, schema-enforced tables normalized to third normal form (3NF) or canonical domain entities. All PII tokenization defined in `DRD-SEC-209` must complete before data lands in Silver.
* **Gold Layer (`gold_*`):** Business-aggregated dimensional models, star schemas, and feature tables optimized for BI consumption and ML inference. Direct ad-hoc user queries are permitted only on Gold views and tables.

### 2. Data Freshness & Availability SLA Tiers
Every Gold table in Unity Catalog must declare an `sla_tier` table property (`TBLPROPERTIES ('sla_tier' = 'TIER_0')`):
* **Tier-0 (Mission-Critical Financial & Regulatory):** Maximum data freshness lag of 15 minutes; 99.95% monthly availability; automated PagerDuty escalation (`PD-DATA-TIER1`) within 5 minutes of SLA breach. Example: `prod_dw.gold_fin_rev_ledger`.
* **Tier-1 (Core Operational & Customer Analytics):** Maximum data freshness lag of 60 minutes; 99.9% monthly availability; Slack alert to `#data-ops-alerts` within 15 minutes of breach. Example: `prod_dw.gold_crm_customer_spine`.
* **Tier-2 (Executive Reporting & Historical Planning):** Refreshed once daily by 06:00 UTC; 99.5% monthly availability; business-hours ticket triage only.

### 3. Unity Catalog Fine-Grained Access Control (FGAC)
Access to Gold tables is governed exclusively via Unity Catalog groups synchronized from Okta—granting privileges to individual user emails is blocked by CI/CD policy validation (`UC-POLICY-004`). Regional data residency compliance requires dynamic row-level security on multi-region tables using Unity Catalog row filters. Specifically, `prod_dw.gold_fin_rev_ledger` enforces row filter function `prod_dw.security.row_filter_fin_region(merchant_country_code)`, restricting European finance analysts (`okta-grp-finops-emea`) to `EEA` and `UK` country codes while restricting North American analysts (`okta-grp-finops-amer`) to `US` and `CA`.

### 4. Compute Governance & FinOps Tagging
All automated Databricks job clusters and SQL Warehouses must run on Databricks Runtime (DBR) 15.4 LTS or newer with Photon vectorization enabled for Gold `MERGE` workloads. Interactive all-purpose clusters are prohibited from running scheduled production workflows and must enforce an automatic idle termination timeout of 30 minutes. Every cluster policy injects mandatory AWS billing tags (`cost_center_id`, `domain_owner`, `env_tier`, and `sla_tier`); jobs missing valid cost center tags fail pre-flight admission control with error `INFRA-TAG-301`.

---

# DOC_START | doc_id: RUN-OPS-312 | doc_type: Runbook | sector: DataEngineering
## Operational Runbook: Delta Lake Streaming Deadlocks, Checkpoint Corruption & Schema Drift Recovery (v5.0)
**Owner:** Data Platform Site Reliability Engineering (SRE)  
**Escalation Policy:** `PD-DATA-TIER1` (10-minute acknowledgement SLA, 30-minute mitigation SLA)  
**Primary Dashboard:** Grafana — `Lakehouse Streaming Health & Lag Overview`  

### 1. Resolving Concurrent Merge Deadlocks (`ERR-ETL-4092`)
* **Symptom:** The Tier-0 Structured Streaming job `job_fin_ledger_merge` aborts with `io.delta.exceptions.ConcurrentAppendException` and logs error code `ERR-ETL-4092` while committing micro-batches to `prod_dw.gold_fin_rev_ledger`.
* **Root Cause:** An ad-hoc or overlapping `OPTIMIZE ... ZORDER BY` or `VACUUM` maintenance job modified files in the same `settlement_date` partition concurrently with an active micro-batch `MERGE INTO` transaction, causing optimistic concurrency control validation to fail.
* **Step-by-Step Resolution:**
  1. Open Databricks Workflows and verify whether any manual backfill job (`job_fin_ledger_backfill_*`) or ad-hoc SQL notebook is writing to `prod_dw.gold_fin_rev_ledger`. Cancel any unauthorized manual writer immediately.
  2. Temporarily pause the scheduled compaction workflow `maint_fin_zorder_daily` so it does not contend for partition locks during catch-up.
  3. Inspect the checkpoint commit log in `dbfs:/checkpoints/fin_ledger_v4/commits/` to verify the last cleanly committed batch ID (e.g., batch `48210`).
  4. Restart `job_fin_ledger_merge` directly from its existing checkpoint directory `dbfs:/checkpoints/fin_ledger_v4/`. **CRITICAL WARNING:** Never delete or clear `dbfs:/checkpoints/fin_ledger_v4/` during deadlock recovery; wiping the checkpoint replays unwatermarked Kafka offsets from earliest retention and introduces duplicate settlement rows into the revenue ledger.
  5. Monitor batch processing duration in Grafana until `inputRowsPerSecond` exceeds `processedRowsPerSecond` and streaming lag drops below the 20-minute SLA threshold, then re-enable `maint_fin_zorder_daily`.

### 2. Handling Upstream Avro Schema Drift (`ERR-ETL-5108`)
* **Symptom:** Streaming ingestion halts with `ERR-ETL-5108: Incompatible Avro schema evolution detected` on Kafka topic `kafka.prod.payments.settlement.v2`, accompanied by `org.apache.avro.SchemaValidationException`.
* **Root Cause:** An upstream payments microservice deployed a new Avro producer schema (e.g., `v2.15`) containing a breaking change—typically adding a non-nullable field without a default value or renaming an existing field—violating Confluent Schema Registry `BACKWARD` compatibility rules.
* **Step-by-Step Resolution:**
  1. Query Confluent Schema Registry to diff the latest subject version against baseline `v2.14`:
     `curl -s https://schema-registry.prod.internal/subjects/kafka.prod.payments.settlement.v2-value/versions/latest | jq .`
  2. If the upstream producer added a nullable union type `["null", "string"]` without `"default": null`, quarantine bad messages by setting `.option("mode", "PERMISSIVE")` and `.option("columnNameOfCorruptRecord", "_corrupt_record")` via the emergency job parameter `enable_permissive_fallback=true`, then restart `job_fin_ledger_merge`.
  3. If a required field was dropped or renamed, keep the streaming job paused to prevent downstream `REJ-FIN-*` cascade failures. Page the Payments Gateway on-call engineer via `PD-PAYMENTS-CORE` to roll back the producer schema or publish a hotfix adapter.

### 3. Recovering from RocksDB State Store OOM (`ERR-ETL-6033`)
* **Symptom:** Executor containers terminate with exit code `137` (SIGKILL) and driver logs report `ERR-ETL-6033: RocksDB native memory allocation exceeded container limit` during peak settlement windows.
* **Root Cause:** A flash-sale event or batch retry caused a massive spike in distinct `transaction_uuid` keys tracked within the 72-hour watermark window, exhausting off-heap native memory allocated to the RocksDB state store.
* **Step-by-Step Resolution:**
  1. Edit the job cluster configuration for `job_fin_ledger_merge` to scale worker node type from `i3en.2xlarge` (64 GB RAM) to `i3en.4xlarge` (128 GB RAM) and set Spark configuration `spark.sql.streaming.stateStore.rocksdb.maxMemoryUsageMB` to `32768`.
  2. Increase shuffle partitions is **not** allowed mid-stream because `spark.sql.shuffle.partitions` is fixed at `400` in the existing RocksDB state checkpoint. Do not alter shuffle partition count without a planned state migration.
  3. Resume the job and verify that RocksDB compaction completes cleanly within two micro-batch intervals.

---

# DOC_START | doc_id: RUN-SEC-355 | doc_type: Runbook | sector: Security
## Operational Runbook: Compromised Service Principal Containment & Emergency KMS Key Revocation (v2.4)
**Owner:** Security Operations Center (SOC) & Cloud Security Engineering  
**Escalation Policy:** `PD-SEC-CRITICAL` (5-minute acknowledgement SLA, 15-minute containment SLA)  
**Triggering Alerts:** `SEC-ALERT-9012` (Unapproved Detokenization Spike) or `SEC-ALERT-9045` (Anomalous SPIFFE SVID Issuance)  

### 1. Triage & Blast Radius Assessment (Minutes 0–5)
When `SEC-ALERT-9012` fires in Splunk SIEM—indicating either a workload detokenizing more than 5,000 PII/PAN records per minute outside normal batch windows or an interactive query missing a valid `jira_ticket_ref`—the on-call Security Engineer must immediately execute the Splunk triage correlation search `soc_triage_kms_caller_blast_radius`:
* Identify the exact `spiffe_id`, Kubernetes namespace, pod name, and `iam_role_arn` initiating the calls.
* Determine which AWS KMS key aliases (`kms-key-prod-pii-04`, `kms-key-prod-pan-09`, or `kms-key-prod-cust-dek-02`) were accessed and enumerate the distinct `unified_customer_id` or `pan_last4` records exposed.

### 2. Immediate Containment & Credential Revocation (Minutes 5–15)
If unauthorized access or workload compromise is confirmed, isolate the workload before rotating cryptographic keys to prevent breaking legitimate production pipelines:
1. **Revoke Vault Dynamic Leases:** Execute `vault lease revoke -prefix aws/creds/prod-data-ingest-role` and `vault lease revoke -prefix pki_int/issue/eks-prod` to immediately invalidate active dynamic AWS credentials and X.509 SVIDs held by the compromised service.
2. **Apply Network Quarantine:** Label the compromised Kubernetes pods with `security.company.io/quarantine=true`. The Calico GlobalNetworkPolicy `deny-all-quarantined-pods` automatically severs all ingress and egress traffic—including connectivity to `svc-token-vault.pci.internal`—within 2 seconds while preserving container memory for forensic capture.
3. **Attach Explicit IAM Deny Policy:** Attach managed deny policy `arn:aws:iam::123456789012:policy/DenyAllKMSAndS3Emergency` to the compromised `iam_role_arn`.

### 3. Emergency KMS Key Rotation Procedure
If raw key material or a wrapping key is suspected compromised, rotate the affected CMK (`kms-key-prod-pii-04` or `kms-key-prod-cust-dek-02`):
1. Trigger immediate on-demand key rotation in AWS KMS (`aws kms rotate-key-on-demand --key-id alias/kms-key-prod-pii-04`). AWS KMS retains prior backing key versions transparently for historical decryption while encrypting all new records under the newly generated key material.
2. If historical key versions must be disabled entirely due to confirmed key exfiltration, notify Data Platform SRE (`PD-DATA-TIER1`) first, because disabling historical key material will cause `STTM-CRM-218` and `STTM-FIN-104` lookups against historical records to fail with `KMS.DisabledException` until affected partitions are re-encrypted via the offline re-keying Spark job `job_sec_kms_reencrypt_backfill`.

### 4. Regulatory Breach Notification Clock
Under GDPR Article 33 and PCI-DSS v4.0 Incident Response mandates, if forensic logs confirm that unencrypted PII or PAN data left the VPC perimeter, the Incident Commander must notify the Data Protection Officer (DPO) and Legal Counsel within **4 hours** of confirmation so that supervisory authority notifications can be filed well inside the statutory **72-hour** regulatory deadline.

---

# DOC_START | doc_id: ADR-FIN-019 | doc_type: ADR | sector: FinOps
## Architecture Decision Record: Migrating Revenue Attribution from Nightly Batch Spark to Micro-Batch Delta Streaming
**Status:** Accepted & Implemented (2026-06-01)  
**Author:** Principal Data Architect, FinOps Domain  
**Reviewers:** VP Treasury Operations, Director of Data Engineering, Enterprise Security  

### 1. Context & Problem Statement
Prior to Q2 2026, enterprise revenue reporting relied on a legacy nightly batch Spark pipeline (`etl_nightly_rev_v1`) scheduled at 02:00 UTC that processed the prior calendar day's settlement files from S3 landing zones. Because global payment settlements span UTC+9 (APAC) through UTC-8 (US West), the 02:00 UTC cutoff left up to 34% of daily EMEA and Americas card settlements unrecorded until T+1 (up to 30 hours after transaction capture).

This T+1 visibility lag created two severe operational problems:
1. **Treasury Liquidity Blind Spots:** Treasury Operations could not accurately forecast intra-day cash positions across multi-currency Nostro accounts, forcing the company to draw down an average of $14.5M daily on a revolving credit facility at 6.4% APR (~$928,000 annualized interest expense) as a precautionary liquidity buffer.
2. **Delayed Fraud & Chargeback Detection:** Automated risk models downstream of `gold_fin_rev_ledger` detected compromised merchant accounts up to 24 hours too late to halt payouts.

### 2. Evaluated Architectural Options
* **Option 1 — Optimize Legacy Nightly Batch & Run Every 4 Hours:** Re-run `etl_nightly_rev_v1` six times per day using full-partition overwrites. *Rejected:* Full daily partition re-scans and overwrites scaled compute costs linearly ($4,200/month increase) while still failing to meet Treasury's 20-minute freshness requirement.
* **Option 2 — Apache Flink on Amazon EKS:** Build a low-latency continuous streaming pipeline using Apache Flink deployed on self-managed EKS clusters writing to Apache Iceberg tables. *Rejected:* Although Flink offered sub-second latency, the organization lacked dedicated Flink operational expertise, and maintaining dual table formats (Iceberg alongside existing Databricks Unity Catalog Delta tables) fragmented governance and Unity Catalog row-level security (`row_filter_fin_region`).
* **Option 3 — Databricks Structured Streaming with RocksDB State Store & Delta MERGE (Selected):** Ingest directly from Kafka topic `kafka.prod.payments.settlement.v2` on a 15-minute micro-batch trigger (`STTM-FIN-104`), maintaining a 72-hour RocksDB watermark state store and executing idempotent `MERGE INTO` operations into `prod_dw.gold_fin_rev_ledger` with Deletion Vectors enabled.

### 3. Decision Consequences & Trade-Offs
* **Positive Outcomes:** Reduced end-to-end settlement reporting latency from ~26 hours to a p95 of 14.2 minutes (comfortably inside the 20-minute Tier-0 SLA). Treasury eliminated precautionary credit line draws, saving ~$928,000 annually in interest expenses.
* **Negative Trade-Offs & Mitigations:** Continuous streaming clusters increased raw Databricks DBU compute spend for the FinOps domain by 18% (~$11,400/month, or $136,800/year), yielding a net annual savings of ~$791,200. Additionally, concurrent `MERGE` operations introduced optimistic concurrency collisions with `OPTIMIZE` jobs (`ERR-ETL-4092`), which was mitigated by enabling Delta Deletion Vectors and codifying the partition maintenance schedule in `RUN-OPS-312`.
* **Deprecation:** Legacy pipeline `etl_nightly_rev_v1` was placed in read-only shadow mode on July 1, 2026, and permanently decommissioned on August 15, 2026.