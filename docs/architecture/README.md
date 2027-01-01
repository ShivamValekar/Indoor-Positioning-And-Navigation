# docs/architecture

WHAT THIS FOLDER MUST HOLD: the original design diagrams and the project report. They are the reference for every other folder.

| File | What it shows | Code that implements it |
|---|---|---|
| hardware_architecture.pdf | beacons + Wi-Fi routers -> mobile tag -> laptop | firmware/ (tag + anchors), config/anchors.yaml |
| software_data_pipeline_architecture.pdf | raw inputs -> parser -> algorithms (KNN, trilateration, EKF) -> A* + GUI, with a DB | server/ (schema, ingest, preprocess, positioning, navigation, ui) and server/storage/ (the DB) |
| network_architecture.pdf | air interface, Wi-Fi, cloud MQTT broker, laptop server | server/ingest/ (today: USB serial + UDP; MQTT is future scope) |
| functional_architecture.pdf | layers: sensing, processing, application | the same layers as the folder structure in README.md |
| project_report.docx | the full written report | docs/decisions.md records where the code differs from the report |

Depends on: nothing (documents only). Used by: anyone reading the code for the first time.
