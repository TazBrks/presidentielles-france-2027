# Demo outline (about 5 minutes)

The person who gives the demo is drawn at random just before: every team member must be able to do it.

## Before the session
1. The raw data is in `data/raw/` (see the README).
2. The notebook `notebooks/BOURKHIS_notebook.ipynb` has been run once from start to finish, so that `data/processed/` exists.
3. Have the notebook open and `docs/BOURKHIS_dashboard.html` ready in a tab, in case the Dash server does not start.

## During the demo
1. **Header and description** (30 s): team, GitHub link, the three dimensions of the dataset, the table of indicators.
2. **Exploration** (30 s): run `main()`. Show for one table the number of rows and columns, the types, the missing values and the value ranges.
3. **Query 1** (45 s): the top four of each election, the national curve of the families, abstention, then the counter-intuitive result on immigration (correlation -0.37 with the far right, +0.71 with the radical left).
4. **Query 2** (45 s): the table of rules. Read the first rule and explain support, confidence, lift.
5. **Query 3** (1 min): the series of the 2027 polls and its ARIMA forecast ("2027 polls" tab), the table comparing the methods on 2017 and 2022, then the test of the map (1.2 points of error when keeping the 2022 gap) and the 2027 map. Then the full backtest (5 months before, the polls were badly wrong: Mélenchon 2022 announced at 11%, he got 24%).
6. **Query 4** (45 s): K-means on the vote alone (silhouette 0.20, scattered groups), then the spatial clustering on the vote and the position (silhouette 0.27, spatial coherence 0.81 against 0.74): the map shows 6 large areas.
7. **Dashboard** (1 min): `main()` launches it at the end (link http://127.0.0.1:8050).
   - Map and evolution: far right, drag the slider from 2002 to 2027*, click on a department.
   - Vote and territories: median standard of living, correlation of -0.50.
   - Groups of departments (vote + position, then vote only), then Association rules.

## Likely questions
- **Why political families?** The candidates change at each election, and the political label is empty in 2017 and 2022.
- **Why a trend and not a forecast?** The backtest shows that the map is reliable (about 1 point of error per department when the national result is known), but the national level comes from the polls, taken 5 months before the election.
- **Why not extend the slope?** We tested it: on 2017 and 2022, extending the slope has a larger error (1.4 points) than keeping the 2022 gap (1.2 points). The geography of the vote changes little.
- **Where is the time series?** In the polls: a weekly series per family, extended to the vote by an ARIMA(0,1,1). Tested on 2017 and 2022 with the polls of the time, its error on the national result is 4.2 points, against 5.3 for the weighted mean and 4.5 for the last poll. On the elections themselves, ARIMA makes no sense: 5 points per series. That is why the map keeps the 2022 gap.
- **Why ARIMA rather than the mean of the polls?** The weighted mean (30-day half-life) reacts late to shifts in opinion. On 2017 and 2022, ARIMA(0,1,1) is one point more accurate on average. The gain remains modest: it was only tested on 2 elections.
- **Why is the silhouette low (0.20 and 0.27)?** The departments form a continuum; the groups are real but overlap.
- **Does immigration explain the far-right vote?** Not at the department level: the correlation is negative (-0.37) and zero outside Île-de-France and the Mediterranean. Pas-de-Calais and Aisne vote heavily for the far right with 3 to 5% of immigrants. Added to income and poverty, it still improves the model (R² from 0.50 to 0.57). We compare departments, not people.
- **What about age and unemployment?** Added from INSEE, for the year of each election. Of the two, unemployment is what weighs on the far right (+3.3 points per standard deviation, correlation +0.41): R² from 0.56 to 0.61. Age matters mostly for abstention (more people aged 60 and over, less abstention): R² from 0.52 to 0.58. On its own, the share of people aged 60 and over follows the far right (+0.30), but it adds almost nothing once rurality is taken into account. The share of 20-39 year-olds stays out of the model: correlated at -0.91 with the share of 60 and over.
- **What about education and socio-professional categories?** We tested three models: education, socio-professional categories, both. Education wins: far-right R² from 0.61 to 0.77 (0.73 with the socio-professional categories), abstention from 0.58 to 0.78. The share of bachelor's degree holders is the strongest factor of the model (-6.4 points per standard deviation). Both together add nothing: bachelor's degree holders and managers are correlated at 0.97. With 12 indicators for 96 departments, the R² is optimistic; in cross-validation it is lower, but education is still what improves it the most.
- **Why ACLED by region?** The free access only gives the aggregated version; the full version has been requested.
- **What does `LANCER_DASHBOARD=0` do?** It runs the notebook without launching the server (tests).
- **Who will win in 2027?** Outside the project (appendix, personal curiosity): Le Pen leads in every second-round poll (55% against Philippe), but the polls overestimated her by 2 to 4 points in 2017 and 2022, and 5 months before the vote they were badly wrong in the first round. Against Philippe, the run-off remains open.
- **Where do the national figures come from?** From the sum of the single table, so from metropolitan France alone. The shares of the families are within a few tenths of the official figures; abstention is 2 points lower, because overseas territories and citizens abroad vote less.
- **How are the sources linked?** By common keys: department code, INSEE code of the municipality, region, election date, political family. The single table (`table_unique.parquet`) gathers them, and `verifier_cles` shows that the 96 metropolitan departments are found in every source.
- **Why two clusterings?** The first one groups the departments that vote alike, wherever they are. The second one, spatial, adds the position: it gives connected areas, which is what is expected from a spatial clustering.
