# data/ground_truth/

WHAT IT MUST HOLD: `points.csv` - spots where you know the exact position (tape marks on the floor). Columns: `label,x,y,floor` (metres).
The file cannot contain comment lines (it is read as plain CSV).

Read by: scripts/evaluate.py (stand the tag on each spot, compare the guess with the truth). Coordinates use the same origin as config/map_room1.txt and config/anchors.yaml.
Depends on: a fingerprint survey in the database (scripts/run_survey.py) if you want the KNN method evaluated.
