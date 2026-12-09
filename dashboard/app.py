"""Dash dashboard: French presidential elections 2002-2022 and the 2027 trend.

Run the notebook first (notebooks/BOURKHIS_notebook.ipynb), which creates the files in data/processed,
then: python dashboard/app.py

Code identifiers (functions, variables, columns) are kept in French, like in the notebook; all displayed text is in English.
"""
from pathlib import Path
import json

import pandas as pd
import plotly.express as px
from dash import Dash, Input, Output, dash_table, dcc, html

EQUIPE = ['Manel HASSAN', "Tasnim BOURKHIS (team leader)", 'Julia PLAYE-LORENTE', 'Marie BARDET', 'Inès BENBARA', 'Karell Steve JODOM CHOUDJA']
DATASET = "Données des élections agrégées (aggregated election data, data.gouv.fr), presidential elections 2002-2022"

DOSSIER = Path(__file__).resolve().parent.parent / "data"
PROCESSED = DOSSIER / "processed"

FAMILLES = {
    "extreme_gauche": "Far left", "gauche_radicale": "Radical left", "gauche": "Left",
    "ecologistes": "Greens", "centre": "Centre", "droite": "Right",
    "souverainistes": "Sovereigntists", "extreme_droite": "Far right", "divers": "Others",
}
INDICATEURS = {
    "niveau_vie_median": "Median standard of living (€)", "taux_pauvrete": "Poverty rate (%)",
    "part_immigres": "Share of immigrants",
    "indice_gini": "Gini index", "part_revenu_chomage": "Unemployment share of income (%)",
    "densite": "Density (inhab./km²)", "part_population_rurale": "Share of rural population",
    "manifestations_pour_100k": "ACLED protests per 100,000 inhab. (region)",
    "taux_chomage": "Unemployment rate (%)", "part_20_39_ans": "Share of 20-39 year-olds",
    "part_60_ans_et_plus": "Share of people aged 60 and over",
    "part_sans_diplome": "Share with no qualification (aged 15+)", "part_bac3_plus": "Share with a bachelor's degree or higher (aged 15+)",
    "part_ouvriers": "Share of manual workers (workers)", "part_cadres": "Share of managers (workers)",
}


METHODES = {"moyenne_ponderee": "Weighted mean", "dernier": "Last point", "lissage": "Simple smoothing",
            "holt": "Holt (damped)", "arima_011": "ARIMA(0,1,1)", "arima_110": "ARIMA(1,1,0)"}


# Function that loads the files produced by the notebook
# Input: none (reads the single table and the query results in data/processed, and the boundaries)
# Output: boundaries (GeoJSON), department names, then the DataFrames votes, turnout, national
#         evolution, 2022 departments, rules, 2027 poll series, time-series test,
#         and for the bonus tab the 2027 second round and the run-offs
def charger_donnees():
    """Loads the files produced by the notebook."""
    with open(DOSSIER / "reference" / "departements.geojson", encoding="utf-8") as f:
        contours = json.load(f)
    noms = {f["properties"]["code"]: f["properties"]["nom"] for f in contours["features"]}
    # The single table (one row per department and per round, 2027 = trend) feeds the maps of the vote
    # and of abstention
    table = pd.read_parquet(PROCESSED / "table_unique.parquet")
    table = table[table["code_departement"].isin(noms)]
    premier_tour = table[table["tour"] == 1]
    votes = premier_tour.melt(id_vars=["code_departement", "annee"],
                              value_vars=[c for c in table.columns if c.startswith("vote_")],
                              var_name="famille", value_name="part_exprimes")
    votes["famille"] = votes["famille"].str.removeprefix("vote_")
    votes["departement"] = votes["code_departement"].map(noms)
    participation = table[~table["est_tendance"]]
    evolution = pd.read_parquet(PROCESSED / "evolution_nationale.parquet")
    departements = pd.read_parquet(PROCESSED / "departements_2022.parquet")
    departements["departement"] = departements["code_departement"].map(noms)
    regles = pd.read_parquet(PROCESSED / "regles_association.parquet")
    second_tour = pd.read_parquet(PROCESSED / "second_tour_2027.parquet")
    second_tour = second_tour[second_tour["code_departement"].isin(noms)]
    second_tour["departement"] = second_tour["code_departement"].map(noms)
    duels = pd.read_parquet(PROCESSED / "duels_2027.parquet")
    serie = pd.read_parquet(PROCESSED / "serie_sondages_2027.parquet")
    tests = pd.read_parquet(PROCESSED / "test_series_temporelles.parquet")
    return contours, noms, votes, participation, evolution, departements, regles, second_tour, duels, serie, tests


(CONTOURS, NOMS, VOTES, PARTICIPATION, EVOLUTION, DEPARTEMENTS, REGLES,
 SECOND_TOUR, DUELS, SERIE_2027, TESTS_SERIES) = charger_donnees()
ANNEES = sorted(VOTES["annee"].unique())


# Function that draws the map of the groups of departments
# Input: column of the partition ("nom_cluster" or "nom_cluster_spatial")
# Output: Plotly figure (map)
def figure_clusters(colonne="nom_cluster"):
    fig = px.choropleth(DEPARTEMENTS, geojson=CONTOURS, locations="code_departement",
                        featureidkey="properties.code", color=colonne, hover_name="departement",
                        category_orders={colonne: sorted(DEPARTEMENTS[colonne].unique())},
                        labels={colonne: "Group", "code_departement": "Department"})
    fig.update_geos(fitbounds="locations", visible=False)
    titre = "Groups of departments (vote only)" if colonne == "nom_cluster" else "Spatial clustering (vote + position)"
    fig.update_layout(title=titre, margin=dict(l=0, r=0, t=40, b=0),
                      legend=dict(orientation="h", y=-0.05, title=None))
    return fig


# Function that plots the weekly series of the 2027 polls and the ARIMA forecast on first-round day
# Input: none (SERIE_2027: weeks of polls then one "forecast" point per family)
# Output: Plotly figure (solid lines, forecast as dotted lines)
def figure_serie_2027(familles=("extreme_droite", "gauche_radicale", "centre", "droite", "gauche")):
    df = SERIE_2027[SERIE_2027["famille"].isin(familles)].copy()
    df["famille"] = df["famille"].map(FAMILLES)
    fig = px.line(df[df["type"] == "polls"], x="semaine", y="part", color="famille",
                  labels={"famille": "Family", "semaine": "Week"},
                  title="2027 polls by family (weekly series) and forecast for the first round (dotted)")
    for trace in list(fig.data):
        f = df[df["famille"] == trace.name].sort_values("semaine")
        fig.add_scatter(x=f["semaine"].iloc[-2:], y=f["part"].iloc[-2:], mode="lines+markers", showlegend=False,
                        line={"dash": "dot", "color": trace.line.color})
    fig.update_yaxes(tickformat=".0%", title="Share of voting intentions")
    fig.update_xaxes(title=None)
    fig.update_layout(legend={"orientation": "h", "y": -0.12, "title": None})
    return fig


# Function that compares the mean voting profile of each group
# Input: column of the partition
# Output: Plotly figure (grouped bars)
def figure_profils(colonne="nom_cluster"):
    colonnes = [c for c in DEPARTEMENTS.columns if c.startswith("vote_") and c != "vote_divers"] + ["taux_abstention"]
    profils = DEPARTEMENTS.groupby(colonne)[colonnes].mean().reset_index().melt(
        id_vars=colonne, var_name="indicateur", value_name="part")
    profils["indicateur"] = profils["indicateur"].map(
        lambda c: "Abstention" if c == "taux_abstention" else FAMILLES[c.replace("vote_", "")])
    fig = px.bar(profils, x="indicateur", y="part", color=colonne, barmode="group",
                 category_orders={colonne: sorted(DEPARTEMENTS[colonne].unique())},
                 labels={colonne: "Group"},
                 title="Mean profile of each group (2022 first round)")
    fig.update_yaxes(tickformat=".0%", title=None)
    fig.update_layout(xaxis_title=None, legend=dict(orientation="h", y=-0.25, title=None))
    return fig

app = Dash(__name__, title="French presidential elections 2002-2027")

app.layout = html.Div(style={"fontFamily": "sans-serif", "maxWidth": "1200px", "margin": "auto"}, children=[
    html.H1("French presidential elections: 2002-2022 and the 2027 trend"),
    html.P([html.B("Team: "), ", ".join(EQUIPE), html.Br(), html.B("Dataset: "), DATASET]),
    html.P("First-round results by department (data.gouv.fr). 2027: trend built from the departments' "
           "2022 gaps to the national level and the national level forecast by ARIMA(0,1,1) on the weekly poll series. It is a trend, not a forecast (2027* on the slider)."),
    dcc.Tabs([
        dcc.Tab(label="Map and evolution", children=[
            html.Div(style={"display": "flex", "gap": "20px", "margin": "15px 0"}, children=[
                html.Div([html.Label("Political family"),
                          dcc.Dropdown(id="famille", value="extreme_droite", clearable=False,
                                       options=[{"label": v, "value": k} for k, v in FAMILLES.items()])],
                         style={"width": "300px"}),
                html.Div([html.Label("Election"),
                          dcc.Slider(id="annee", min=ANNEES[0], max=ANNEES[-1], step=None, value=2022,
                                     marks={int(a): ("2027*" if a == 2027 else str(a)) for a in ANNEES})],
                         style={"flex": 1, "paddingRight": "40px"}),
            ]),
            html.Div(style={"display": "flex"}, children=[
                dcc.Graph(id="carte", style={"flex": 1, "height": "600px"}),
                dcc.Graph(id="evolution-departement", style={"flex": 1, "height": "600px"}),
            ]),
            dcc.Graph(id="evolution-nationale"),
        ]),
        dcc.Tab(label="2027 polls (time series)", children=[
            html.P("The 2027 national level comes from the weekly series of the polls, extended to the first round "
                   "by an ARIMA(0,1,1) model. The method was chosen by a test on 2017 and 2022: the national result "
                   "is forecast with only the polls published 5 months or 1 month before the vote.",
                   style={"margin": "15px 0"}),
            dcc.Graph(figure=figure_serie_2027(), style={"height": "550px"}),
            html.B("Mean error on the national result (points), by method"),
            dash_table.DataTable(
                data=TESTS_SERIES.pivot_table(index="methode", values="erreur_moyenne_points", columns="fenetre")
                .assign(moyenne=lambda t: t.mean(axis=1)).sort_values("moyenne").round(2).reset_index()
                .assign(methode=lambda t: t["methode"].map(METHODES)).to_dict("records"),
                columns=[{"name": n, "id": c} for c, n in [("methode", "Method"), ("5 months before", "5 months before"),
                                                          ("1 month before", "1 month before"), ("moyenne", "Mean")]],
                style_cell={"fontFamily": "sans-serif", "padding": "6px", "textAlign": "left"},
                style_header={"fontWeight": "bold"}),
        ]),
        dcc.Tab(label="Abstention", children=[
            html.Div(style={"width": "300px", "margin": "15px 0"}, children=[
                html.Label("Election"),
                dcc.Dropdown(id="election-abstention", clearable=False, value="2022_pres_t1",
                             options=sorted(PARTICIPATION["id_election"].unique()))]),
            dcc.Graph(id="carte-abstention", style={"height": "600px"}),
        ]),
        dcc.Tab(label="Vote and territories (2022)", children=[
            html.Div(style={"display": "flex", "gap": "20px", "margin": "15px 0"}, children=[
                html.Div([html.Label("Indicator"),
                          dcc.Dropdown(id="indicateur", value="niveau_vie_median", clearable=False,
                                       options=[{"label": v, "value": k} for k, v in INDICATEURS.items()])],
                         style={"width": "400px"}),
                html.Div([html.Label("Vote (2022 first round)"),
                          dcc.Dropdown(id="famille-nuage", value="extreme_droite", clearable=False,
                                       options=[{"label": v, "value": k} for k, v in FAMILLES.items()
                                                if f"vote_{k}" in DEPARTEMENTS])],
                         style={"width": "300px"}),
            ]),
            dcc.Graph(id="nuage", style={"height": "600px"}),
        ]),
        dcc.Tab(label="Groups of departments", children=[
            html.P("K-means on the voting profile in the 2022 first round (share of each family and abstention). "
                   "The spatial clustering adds the position of the department (latitude, longitude), which weighs as much as "
                   "the vote: the groups form connected areas. The number of groups is chosen with the "
                   "silhouette score.", style={"margin": "15px 0"}),
            html.Div(style={"width": "300px", "marginBottom": "10px"}, children=[
                html.Label("Partition"),
                dcc.Dropdown(id="decoupage", value="nom_cluster_spatial", clearable=False,
                             options=[{"label": "Vote + position (spatial)", "value": "nom_cluster_spatial"},
                                      {"label": "Vote only", "value": "nom_cluster"}])]),
            html.Div(style={"display": "flex"}, children=[
                dcc.Graph(id="carte-clusters", style={"flex": 1, "height": "600px"}),
                dcc.Graph(id="profil-clusters", style={"flex": 1, "height": "600px"}),
            ]),
        ]),
        dcc.Tab(label="Association rules", children=[
            html.P("Apriori on the profiles of the departments (above or below the median). "
                   "Support: share of the departments concerned. Confidence: share of the departments with the "
                   "antecedents that also have the consequent. Lift > 1: the rule is more frequent than chance.",
                   style={"margin": "15px 0"}),
            dash_table.DataTable(
                data=REGLES.round(2).to_dict("records"),
                columns=[{"name": n, "id": c} for c, n in [("antecedents", "If the department has..."),
                                                          ("consequents", "then it often has..."),
                                                          ("support", "Support"), ("confidence", "Confidence"),
                                                          ("lift", "Lift")]],
                style_cell={"fontFamily": "sans-serif", "padding": "8px", "textAlign": "left"},
                style_header={"fontWeight": "bold"}),
        ]),
        dcc.Tab(label="Bonus: 2027 second round (outside the project)", children=[
            html.P("Personal curiosity, outside the project (another source: the second-round polls). Le Pen's score by department in each run-off: weighted mean of the polls of that run-off, "
                   "plus each department's gap to the national level in the 2022 second round. Only the current run-offs are shown "
                   "(polled at least 10 times in the last 6 months). Caution: in 2017 and 2022, "
                   "the polls overestimated Le Pen by 2 to 4 points in the second round.", style={"margin": "15px 0"}),
            html.Div(style={"width": "300px", "marginBottom": "10px"}, children=[
                html.Label("Le Pen's opponent"),
                dcc.Dropdown(id="adversaire", value="Philippe", clearable=False,
                             options=sorted(SECOND_TOUR["adversaire"].unique()))]),
            html.Div(style={"display": "flex"}, children=[
                dcc.Graph(id="carte-second-tour", style={"flex": 2, "height": "600px"}),
                html.Div(style={"flex": 1, "paddingTop": "40px"}, children=[
                    html.B("Mean of the polls per run-off (Le Pen's score, %)"),
                    dash_table.DataTable(
                        data=DUELS.round(1).astype({"dernier_sondage": str}).to_dict("records"),
                        columns=[{"name": n, "id": c} for c, n in [("adversaire", "Opponent"),
                                                                  ("nb_sondages", "Polls"),
                                                                  ("score_rn", "Le Pen"), ("min", "Min"),
                                                                  ("max", "Max")]],
                        style_cell={"fontFamily": "sans-serif", "padding": "6px", "textAlign": "left"},
                        style_header={"fontWeight": "bold"}),
                ]),
            ]),
        ]),
    ]),
])


# Function that draws a map of the departments coloured by a column
# Input: DataFrame with code_departement, column to colour, title, legend label
# Output: Plotly figure (map)
def carte(df, colonne, titre, etiquette):
    fig = px.choropleth(df, geojson=CONTOURS, locations="code_departement", featureidkey="properties.code",
                        color=colonne, hover_name="departement", color_continuous_scale="Viridis",
                        labels={colonne: etiquette, "code_departement": "Department"})
    fig.update_geos(fitbounds="locations", visible=False)
    fig.update_layout(title=titre, margin=dict(l=0, r=0, t=40, b=0))
    return fig


# Function that updates the map of a family for an election (callback)
# Input: chosen family, chosen year (2027 = trend)
# Output: Plotly figure (map)
@app.callback(Output("carte", "figure"), Input("famille", "value"), Input("annee", "value"))
def maj_carte(famille, annee):
    df = VOTES[(VOTES["famille"] == famille) & (VOTES["annee"] == annee)]
    titre = f"{FAMILLES[famille]}, {annee} first round" + (" (trend)" if annee == 2027 else "")
    fig = carte(df, "part_exprimes", titre, "Share of valid votes")
    fig.update_coloraxes(colorbar_tickformat=".0%")
    return fig


# Function that plots the history of a family in the clicked department (callback)
# Input: chosen family, click on the map (Paris by default)
# Output: Plotly figure (line)
@app.callback(Output("evolution-departement", "figure"), Input("famille", "value"), Input("carte", "clickData"))
def maj_departement(famille, clic):
    code = clic["points"][0]["location"] if clic else "75"
    df = VOTES[VOTES["code_departement"] == code].copy()
    df["famille"] = df["famille"].map(FAMILLES)
    fig = px.line(df.sort_values("annee"), x="annee", y="part_exprimes", color="famille", markers=True,
                  labels={"famille": "Family"},
                  title=f"{NOMS[code]} ({code}): all families (click on the map to change)")
    fig.update_traces(opacity=0.35)
    fig.update_traces(opacity=1, line_width=4, selector={"name": FAMILLES[famille]})
    fig.add_vline(x=2024.5, line_dash="dot")
    fig.update_yaxes(tickformat=".0%", title="Share of valid votes")
    fig.update_xaxes(title="Year")
    return fig


# Function that plots the national evolution of the families, with the chosen family highlighted (callback)
# Input: chosen family
# Output: Plotly figure (lines)
@app.callback(Output("evolution-nationale", "figure"), Input("famille", "value"))
def maj_nationale(famille):
    df = EVOLUTION.reset_index().melt(id_vars="annee", var_name="famille", value_name="part")
    df["famille"] = df["famille"].map(FAMILLES)
    fig = px.line(df, x="annee", y="part", color="famille", markers=True,
                  labels={"famille": "Family"},
                  title="France: share of valid votes in the first round (2027: ARIMA forecast from the polls)")
    fig.update_traces(opacity=0.35)
    fig.update_traces(opacity=1, line_width=4, selector={"name": FAMILLES[famille]})
    fig.add_vline(x=2024.5, line_dash="dot")
    fig.update_yaxes(tickformat=".0%", title="Share of valid votes")
    fig.update_xaxes(title="Year")
    return fig


# Function that updates the abstention map (callback)
# Input: election identifier (e.g. "2022_pres_t1")
# Output: Plotly figure (map)
@app.callback(Output("carte-abstention", "figure"), Input("election-abstention", "value"))
def maj_abstention(election):
    df = PARTICIPATION[PARTICIPATION["id_election"] == election].copy()
    df["departement"] = df["code_departement"].map(NOMS)
    fig = carte(df, "taux_abstention", f"Abstention: {election}", "Abstention")
    fig.update_coloraxes(colorbar_tickformat=".0%")
    return fig


# Function that crosses the 2022 vote of a family with an indicator, with the correlation (callback)
# Input: name of the indicator, family
# Output: Plotly figure (scatter plot with trend line)
@app.callback(Output("nuage", "figure"), Input("indicateur", "value"), Input("famille-nuage", "value"))
def maj_nuage(indicateur, famille):
    fig = px.scatter(DEPARTEMENTS, x=indicateur, y=f"vote_{famille}", hover_name="departement",
                     trendline="ols" if _statsmodels_disponible() else None,
                     labels={indicateur: INDICATEURS[indicateur], f"vote_{famille}": f"{FAMILLES[famille]} (2022)"},
                     title=f"{FAMILLES[famille]} and {INDICATEURS[indicateur].lower()}, by department")
    correlation = DEPARTEMENTS[indicateur].corr(DEPARTEMENTS[f"vote_{famille}"])
    fig.add_annotation(text=f"Correlation: {correlation:.2f}", xref="paper", yref="paper", x=0.01, y=0.99,
                       showarrow=False)
    fig.update_yaxes(tickformat=".0%")
    return fig


# Function that updates the 2027 second-round map for a run-off (callback)
# Input: name of Le Pen's opponent
# Output: Plotly figure (map of Le Pen's score)
@app.callback(Output("carte-second-tour", "figure"), Input("adversaire", "value"))
def maj_second_tour(adversaire):
    df = SECOND_TOUR[SECOND_TOUR["adversaire"] == adversaire]
    fig = px.choropleth(df, geojson=CONTOURS, locations="code_departement", featureidkey="properties.code",
                        color="part_rn", hover_name="departement", range_color=(0.2, 0.8),
                        color_continuous_scale=[[0, "#1f5fa8"], [0.5, "#f7f7f7"], [1, "#2b0f4a"]],
                        labels={"part_rn": "Le Pen", "code_departement": "Department"})
    fig.update_geos(fitbounds="locations", visible=False)
    fig.update_coloraxes(colorbar_tickformat=".0%")
    gagnes = int((df["part_rn"] > 0.5).sum())
    fig.update_layout(title=f"Le Pen against {adversaire}: Le Pen leads in {gagnes} departments out of {len(df)}",
                      margin=dict(l=0, r=0, t=40, b=0))
    return fig


# Function that switches the partition in the groups tab (callback)
# Input: column of the partition
# Output: two Plotly figures (map, profiles)
@app.callback(Output("carte-clusters", "figure"), Output("profil-clusters", "figure"), Input("decoupage", "value"))
def maj_clusters(colonne):
    return figure_clusters(colonne), figure_profils(colonne)


# Function that checks whether statsmodels is installed (trend line of the scatter plot)
# Input: none
# Output: boolean
def _statsmodels_disponible():
    try:
        import statsmodels  # noqa: F401
        return True
    except ImportError:
        return False


# Function that returns the Dash application
# Input: none
# Output: Dash object (used by main() in the notebook)
def creer_app():
    """Returns the Dash application (used by main() in the notebook)."""
    return app


if __name__ == "__main__":
    # threaded=False: plotly does not like creating several figures at the same time in different threads.
    app.run(debug=False, threaded=False)
