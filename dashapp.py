import plotly.graph_objects as go
import plotly.express as px
import plotly.figure_factory as ff
import dash_bootstrap_components as dbc

import os
import pandas as pd

fig = go.Figure() 
# fig.add_trace( ... )
# fig.update_layout( ... )

from dash import Dash, html, dcc, callback, Output, Input
from main import TimeSeries, csv_to_df, PATH


series = TimeSeries(csv_to_df(os.path.join(PATH, '000063_SZ.csv')))
df = series.time_series
fig = px.histogram(df, x="return", histnorm='probability', 
                nbins=400,  marginal="rug", hover_data=df.columns)

app = Dash(__name__, external_stylesheets=[dbc.themes.SPACELAB])

app.layout = html.Div([
    html.H1(children='Return Distribution', style={'textAlign':'center'}),
    dcc.Dropdown(df.SZindex.unique(), '000001_SZ', id='dropdown-selection'),
    dcc.Graph(id='graph-content', figure=fig)
])

# @callback(
#     Output('graph-content', 'figure'),
#     Input('dropdown-selection', 'value')
# )

# def update_graph(value):
#     dff = df[df.SZindex==value]
#     return px.line(dff, x='year', y='pop')
#     pass

if __name__ == '__main__':
    app.run(debug=True) #debug=True

app.run_server(debug=True, use_reloader=False)  # Turn off reloader if inside Jupyter