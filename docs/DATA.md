# Azibo environmental data

[Português](DATA.pt.md) · **English**

`azibo_volume_data.csv` is the downloaded source series. The preparation script
`scripts/prepare_azibo_data.py` converts stored volume to a percentage of the
reservoir's 54,470 dam³ total capacity and writes the March and May observations
to `azibo_volume_data_clean.csv`.

## Missing spring observations

Inspection of the source series and the prepared file found these gaps in the
March/May observations over the spring-data period (1985–2026):

| Year | Missing observation(s) | Treatment in the model |
|---|---|---|
| 1989 | March and May | Excluded from the spring-index series; neither month is present. |
| 2023 | May | March remains in the prepared CSV, but 2023 is excluded from the spring-index series because the May value is missing. |

The spring index for each usable year is `May volume_pct - March volume_pct`,
measured in percentage points. Missing values are not imputed. The data loader
uses only years with both observations. The preparation script reports missing
months when it is run so new gaps can be noticed.

There are 41 spring-year entries in the prepared CSV, but only 40 complete
March/May pairs. The years run from 1985 through 2026, with 1989 absent entirely
from the prepared spring series.
