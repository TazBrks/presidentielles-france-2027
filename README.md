# French presidential elections: analysis of 2002-2022 and the 2027 trend

Final project of the **Programming for Data Science** course.

Team: Manel HASSAN, Tasnim BOURKHIS (team leader), Julia PLAYE-LORENTE, Marie BARDET, Inès BENBARA, Karell Steve JODOM CHOUDJA.

## Goal

Analyse the results of the French presidential elections from 2002 to 2022
(by polling station) along three dimensions: time, space and analytics,
then derive a trend for 2027. The project follows the KDD process.

## Data sources

- data.gouv.fr: "Données des élections agrégées" (aggregated election data, 2002-2022, by polling station)
- data.gouv.fr: "Présidentielle 2027 : sondages, candidatures et projection départementale" (2027 polls, candidacies and department-level projection)
- INSEE: local statistics and time series
- ACLED: events in France (since 2020)
- INSEE, 2022 census: immigration by municipality
- INSEE: population by broad age group and local unemployment rate, by department and by year
- INSEE, 2022 census: education and socio-professional categories by municipality
- 2017-2027 polls (Wikipedia tables, repository hugoC1/sondages_presidentielles)

## Getting the data

The raw data is versioned in `data/raw/`: a `git clone` is enough to run the notebook.
Two exceptions:

- `general_results.parquet` and `candidats_results.parquet` are **extracts** of the data.gouv.fr files,
  limited to the 10 presidential rounds of 2002-2022 (the full candidates file is 161 MB, above GitHub's
  100 MB limit). The columns are identical: the notebook also works with the full files.
- `acled_france_2020_2026.csv` (the full ACLED export) is not versioned. Instead, `data/reference/acled_agrege_region_semaine.csv`
  contains the number of events per week, region and type: this is all the notebook uses, and it reads it
  automatically when the export is missing. With the export in `data/raw/`, the notebook uses the export.

The source of each file:

| File | Source |
|---|---|
| `general_results.parquet` | [data.gouv.fr, Données des élections agrégées](https://www.data.gouv.fr/datasets/donnees-des-elections-agregees) |
| `candidats_results.parquet` | same page |
| 8 CSV files of the 2027 polls (`sondages-presidentielle-2027.csv`, `projection-departementale-1er-tour.csv`, etc.) | [data.gouv.fr, Présidentielle 2027 : sondages, candidatures et projection départementale](https://www.data.gouv.fr/datasets/presidentielle-2027-sondages-candidatures-et-projection-departementale) |
| `sondages.json` (29 polls for 2027, all scenarios) | data.gouv.fr, 2027 voting-intention polls |
| `communes-france-2026.parquet` | [data.gouv.fr, list of French municipalities](https://www.data.gouv.fr/datasets/6745d9ae4524d845d2138193) |
| `FILOSOFI_CC_csv.zip` | [INSEE, Filosofi 2023](https://www.insee.fr/fr/statistiques/8984752) |
| `TD_IMG1A_2022_csv.zip` (optional: already aggregated in `data/reference/immigres_departements_2022.csv`) | [INSEE, 2022 census, immigration](https://www.insee.fr/fr/statistiques/8582054?sommaire=8582058) |
| `estim-pop-dep-sexe-gca-1975-2023.xls` (population by age, each January 1st) | [INSEE, population estimates](https://www.insee.fr/fr/statistiques/1893198) |
| `sl_etc_2026T2.xls` (local unemployment rate, quarterly since 1982) | [INSEE, local unemployment rates](https://www.insee.fr/fr/statistiques/2012804) |
| `base-cc-diplomes-formation-2022_csv.zip` and `base-cc-emploi-pop-active-2022_csv.zip` (not versioned, too heavy: already aggregated in `data/reference/diplomes_csp_departements_2022.csv`) | [INSEE, Diplômes-Formation 2022](https://www.insee.fr/fr/statistiques/8581488) and [Emploi-Population active 2022](https://www.insee.fr/fr/statistiques/8581444) |
| `serie_001759970_*.zip` (consumer price index) | [INSEE, series 001759970](https://www.insee.fr/fr/statistiques/serie/001759970) |
| `acled_france_2020_2026.csv` (aggregated version) | [ACLED Data Export Tool](https://acleddata.com), France, since 2020 |
| `sondages_1er_tour.csv`, `sondages_2nd_tour.csv` (2017, 2022 and 2027 polls, Wikipedia tables) | [hugoC1/sondages_presidentielles](https://github.com/hugoC1/sondages_presidentielles/tree/main/data) |

The tables `data/reference/candidats_familles.csv` (2002-2022) and
`candidats_familles_2027.csv` link each candidate to a political family, to compare the elections with each other.
The department boundaries (`data/reference/departements.geojson`) come from
[france-geojson](https://github.com/gregoiredavid/france-geojson).

**Political families** (same English names everywhere in the project): far left, radical left, left, greens, centre,
right, sovereigntists, far right, others. In the code and the data they keep their French keys (`extreme_gauche`,
`gauche_radicale`, `gauche`, `ecologistes`, `centre`, `droite`, `souverainistes`, `extreme_droite`, `divers`).

**Naming:** code identifiers (functions, variables, column names) are in French, like the source data
(`code_departement`, `exprimes`, `famille`...). All text, comments, charts and labels are in English.

## Structure

```
data/
  raw/          raw data (versioned, except ACLED)
  processed/    cleaned data (generated by the notebook, versioned);
                table_unique.parquet / .csv: the working table that gathers all the sources
  reference/    reference tables (political families)
notebooks/      main notebook BOURKHIS_notebook.ipynb (functions + main)
dashboard/      Dash application
docs/           slides, dashboard export, demo outline
```

## Installation

```bash
pip install -r requirements.txt
```

## Running the notebook, then the dashboard

1. Run `notebooks/BOURKHIS_notebook.ipynb` from start to finish: it creates the files in `data/processed/` (about 20 s).
   The files in `data/processed/` are already versioned: the dashboard can be launched without running the notebook.
2. Launch the dashboard, then open http://127.0.0.1:8050:

```bash
python dashboard/app.py
```

The dashboard has seven tabs: map and evolution by political family (2002-2022 and 2027 trend,
click on a department to see its history), 2027 polls (time series), abstention, link between the
2022 vote and the socio-economic indicators, groups of departments (spatial clustering or vote only),
association rules, and a bonus tab outside the project (2027 second round).

## One single table, common keys

The notebook gathers all the sources in `data/processed/table_unique.parquet`: one row per department
and per round (2002-2022, plus the 2027 trend), 52 columns. The sources are linked by common keys:

| Source | Key |
|---|---|
| Results (polling station) | `code_departement`, `code_commune` (INSEE), `id_election` |
| Municipalities 2026 | `code_insee` → `dep_code`, region |
| Filosofi 2023 | department code |
| Immigration 2022 (census) | municipality code → department |
| Education and socio-professional categories 2022 (census) | municipality code → department |
| Age and unemployment (INSEE) | department code + election year |
| ACLED | region + week (12 months before the election) |
| Price index | month of the election |
| Polls | political family + year |
| Boundaries | department code |

The 96 metropolitan departments find a match in every source (overseas codes differ).

It is the **only working table**: every query reads it, and the national figures are the sum of its rows
(metropolitan France: abstention is about 2 points lower there than the official figure for the whole of France). It also contains
the national poll of the time for each family (`sondage_<famille>`, 2017, 2022 and 2027).

## 2027 trend

**National level: time series of the polls.** The 2027 polls form a weekly series per family,
extended to the first round by an **ARIMA(0,1,1)** model. The model was chosen by a test on 2017 and 2022
(forecasting the national result with only the polls published 5 months or 1 month before the vote) among six methods:

| Method | Mean error (points) |
|---|---|
| ARIMA(0,1,1) (chosen) | 4.2 |
| ARIMA(1,1,0) | 4.2 |
| Holt (damped trend) | 4.3 |
| Last poll | 4.5 |
| Simple exponential smoothing | 4.5 |
| Weighted mean (30-day half-life) | 5.3 |

**Map.** For each department and each family, the notebook keeps the gap to the 2022 national score and
applies it to the forecast national level. A backtest (forecasting 2017 and 2022 with the previous elections, while
knowing the national result) shows that keeping the 2022 gap has the smallest error: 1.2 points per department
and per family, against 1.4 points when extending the slope. With 5 elections per series, an ARIMA would make no sense.

**Full backtest.** The whole method is run again with only the polls available at the time. 5 months before the
first round (today's situation for 2027), the error is 4 to 6 points per department for the main
families (Mélenchon underestimated by 7 to 13 points, the right overestimated by 8 points). 1 month before, the error falls to
2 or 3 points. The far right is the most stable family in the polls.

**Bonus, outside the project: the second round.** In the appendix of the notebook (personal curiosity, another source: the
second-round polls), Le Pen's score in each current run-off (polled at least 10 times in the last 6 months)
plus each department's gap in the 2022 second round.

This is a trend, not a forecast: the main uncertainty remains the national level of the polls.

## Deliverables

- `notebooks/BOURKHIS_notebook.ipynb`: the notebook.
- `docs/BOURKHIS_dashboard.html`: static export of the dashboard (proof that it works).
- `docs/BOURKHIS_slides.pdf`: the presentation slides (format required by the assignment).
- `docs/BOURKHIS_slides.pptx`: the same slides as an editable PowerPoint, with the speaker notes (fonts Dela Gothic One and Trispace, on Google Fonts).
- `docs/demo.md`: demo outline and likely questions.
