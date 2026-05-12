# CDC Pipeline on Databricks

A Change Data Capture (CDC) pipeline built on Databricks that simulates real-world customer record changes and processes them through a Bronze → Silver → Gold medallion architecture using Delta Lake.

## Overview

The pipeline generates 100,000 synthetic CDC events representing customer insert, update, and delete operations, ingests them as raw JSON, and progressively refines them into analytics-ready Delta tables.

## Architecture

![CDC Pipeline Architecture](architecture.png)

## Pipeline Stages

### 1. Setup
- Creates schema `workspace.portfolio_cdc` and a Unity Catalog volume `cdc_files` to store raw input files.

### 2. CDC Data Generation
Generates 100,000 synthetic customer records with randomised operation types:

| Operation | Code | Probability |
|-----------|------|-------------|
| Insert    | `I`  | 70%         |
| Update    | `U`  | 20%         |
| Delete    | `D`  | 10%         |

Each record contains: `customer_id`, `op`, `name`, `email`, `city`, `updated_at`.

Cities covered: Boston, New York, Chicago, Seattle, Austin, San Francisco, Dallas, Miami.

Raw events are written as JSON to:
```
/Volumes/workspace/portfolio_cdc/cdc_files/input/cdc_json
```

### 3. Bronze Layer
Reads the raw JSON and adds an `ingestion_ts` timestamp column. Written as a Delta table:
```
cdc_demo_bronze_customers
```

### 4. Silver Layer
Creates `portfolio_cdc.silver_customers` with an `is_deleted` soft-delete flag. A `MERGE` statement applies CDC semantics:

- **Delete (`D`)** — marks `is_deleted = True`, updates `updated_at`
- **Update (`U`)** — updates all fields, sets `is_deleted = False`
- **Insert (`I` or `U` on new key)** — inserts a new row with `is_deleted = False`

### 5. Gold Layer
Produces `portfolio_cdc.gold_customers_by_city`, a city-level customer count that excludes soft-deleted records:

```sql
SELECT city, COUNT(*) AS number_of_customers
FROM portfolio_cdc.silver_customers
WHERE is_deleted = false
GROUP BY city
```

## Schema

### Silver — `portfolio_cdc.silver_customers`

| Column        | Type      | Description                        |
|---------------|-----------|------------------------------------|
| `customer_id` | BigInt    | Primary key                        |
| `name`        | String    | Customer name                      |
| `email`       | String    | Customer email                     |
| `city`        | String    | Customer city                      |
| `updated_at`  | Timestamp | Timestamp of last CDC event        |
| `is_deleted`  | Boolean   | Soft-delete flag                   |

### Gold — `portfolio_cdc.gold_customers_by_city`

| Column                 | Type   | Description                      |
|------------------------|--------|----------------------------------|
| `city`                 | String | City name                        |
| `number_of_customers`  | Long   | Count of active (non-deleted) customers |

## Requirements

- Databricks Runtime with Unity Catalog enabled
- `workspace` catalog with permissions to create schemas and volumes
- Delta Lake (included in Databricks Runtime)

## Usage

Import `cdc_pipeline.py` into a Databricks workspace as a notebook and run cells sequentially from top to bottom. Each `# COMMAND ----------` separator marks a new notebook cell.
