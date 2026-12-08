Orders pipeline handbook

The orders-ingest job copies daily order files from the landing zone into the raw orders table. It runs once each morning and records the row count in the run log. If the landing zone has no file for the day, the job stops and leaves a note for the on-call engineer.

The facts-build job joins raw orders to the product and customer dimensions. It rejects rows whose product key is missing and writes those rows to a quarantine table. A null product key usually means the product dimension has not been refreshed yet, so check dim-refresh before rerunning facts-build.

The weather-load job pulls hourly readings from a public weather API and stores them by station and hour. Readings that arrive late are merged into the matching hour on the next run. Duplicate readings for the same station and hour are dropped, keeping the first one that arrived.

Click events are rolled up by click-rollup into hourly counts per page. The rollup is incremental: it only reads events that arrived after the last successful run. When a backfill is needed, rerun the rollup for the affected hours rather than for the whole day.

Retention is seven days for landing files and ninety days for raw tables. Curated tables are kept for two years. Deleting landing files early can hide a missed load, so confirm that the raw table has the day before removing its landing file.
