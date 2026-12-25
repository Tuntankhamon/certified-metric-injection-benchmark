# Catalog drift detection

False alarms on the unchanged warehouse: none

| mutation | execution | golden | approval | schema | contract | detected |
|---|---|---|---|---|---|---|
| column renamed | x |  |  | x | x | yes |
| column added (new tax field) |  |  |  | x |  | yes |
| status code recoded F to C |  |  |  |  | x | yes |
| return flag gets a new value |  |  |  |  | x | yes |
| discount now stored in percent |  |  |  |  | x | yes |
| duplicated supplier cost rows |  |  |  | x | x | yes |
| template edited without approval |  | x | x |  |  | yes |
| finance redefines margin, nothing else changes |  |  |  |  |  | NO |

Detected 7 of 8.
