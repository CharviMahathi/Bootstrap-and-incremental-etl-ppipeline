
# Empty Bootstrap Recovery and Self-Healing Incremental Pipeline

## 1. Project Overview

This project implements a self-healing incremental data pipeline that handles initial data loading, incremental processing, failure detection, and automatic recovery.

The pipeline uses MySQL as the source database, Apache Spark for data processing, and Delta Lake for reliable data storage.

A checkpoint-based recovery mechanism allows the pipeline to resume processing from the last successfully processed record after a simulated failure.

## 2. Objectives

- Implement initial bootstrap data loading.
- Process newly inserted records incrementally.
- Monitor pipeline health and checkpoint status.
- Detect pipeline failures.
- Recover interrupted records using valid checkpoints.
- Store processed data in Delta Lake.
- Maintain recovery logs and checkpoint history.

## 3. Technologies Used

- Python
- MySQL
- Apache Spark
- Delta Lake
- PySpark
- MySQL Connector
- Java 21

## 4. Project Architecture

MySQL Source Database
        |
        v
Pipeline Health Monitoring
        |
        v
Checkpoint Validation
        |
        v
Incremental Processing
        |
        v
Apache Spark Processing
        |
        v
Delta Lake Storage

Failure Detection
        |
        v
Recovery Module
        |
        v
Last Valid Checkpoint
        |
        v
Reprocess Pending Records
        |
        v
Update Checkpoint and Recovery Log

## 5. Project Structure

self_healing_pipeline/
|
|-- src/
|   |-- bootstrap.py
|   |-- incremental.py
|   |-- main.py
|   |-- monitoring.py
|   |-- pipeline.py
|   |-- recovery.py
|   |-- test_pipeline.py
|
|-- data/
|   |-- delta_table/
|   |-- delta_test/
|
|-- checkpoints/
|-- output/
|-- requirements.txt
|-- .gitignore
|-- README.md

## 6. Execution

### Install dependencies

pip install -r requirements.txt

### Configure MySQL password

PowerShell:

$env:MYSQL_PASSWORD = Read-Host "Enter your MySQL password"

### Run the pipeline

python src/main.py

### Run unit tests

python -m unittest discover -s src -p "test_pipeline.py" -v

## 7. Recovery Demonstration

The project was tested by inserting new records into MySQL and triggering a simulated pipeline failure.

The recovery mechanism:

1. Detected the simulated failure.
2. Retrieved the last valid checkpoint.
3. Identified two pending records.
4. Reprocessed them using Apache Spark.
5. Stored them in Delta Lake.
6. Updated the checkpoint.
7. Recorded the recovery event in MySQL.

## 8. Verified Results

- MySQL source records: 27
- Delta Lake records: 27
- Recovered records: 2
- Previous checkpoint watermark: 34
- Recovered checkpoint watermark: 38
- Final pipeline state: HEALTHY
- Unit tests passed: 4/4

## 9. Future Enhancements

- Stronger data-integrity validation.
- Improved checkpoint consistency.
- Concurrent execution protection.
- Automated monitoring and alerting.
- More comprehensive failure testing.
