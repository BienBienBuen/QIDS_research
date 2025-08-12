import pandas as pd
import numpy as np
import os
import plotly.express as px
import plotly.graph_objects as go
import matplotlib.pyplot as plt
from plotly.subplots import make_subplots
import plotly.figure_factory as ff
import math
import datetime

__location__ = os.path.realpath(
    os.path.join(os.getcwd(), os.path.dirname(__file__)))
PATH = os.path.join(__location__, "A_1min")

class TimeSeries(object):

    def __init__(self, df:pd.DataFrame):
        self.df = df
        df['return'] = np.log(df['close']/df['open'])
        columns = ['return', 'date_time']
        self.truncate = pd.DataFrame(df, columns=columns)
        self.time_series = df.loc[:,['return']] 


def csv_to_df(csv):
    df = pd.read_csv(csv)
    return df

def append_df(df1, df2):
    df = pd.concat([df1, df2])
    return df

def cleandata(df:pd.DataFrame):
    df['date_time'] = pd.to_datetime(df['date_time'])
    df = df[(df['date_time'].dt.time >= datetime.time(9, 35)) & (df['date_time'].dt.time <= datetime.time(14, 55))]
    
    return df

def split_df(ts:TimeSeries, period:int):
    #split df into chunks and combine the first n chunks to investigate
    df_chunks = np.array_split(ts.time_series, 2000)
    df_combined = df_chunks[0]
    for i in range(period):
        df_combined = append_df(df_combined, df_chunks[i])
    return df_combined
    
def auto_correlation(X:pd.DataFrame, lag: int=1, degree: int=1, abs: bool=False):
    #apply abs and degree to X, getting different autocorrelation metrics
    if abs == True:
        X = X.apply(np.abs).apply(lambda X: X**degree)
        
    else:
        X = X.apply(lambda X: X**degree)
    
    n = len(X)
    data = np.asarray(X)
    mean = np.mean(data)
    c0 = np.sum((data - mean) ** 2) / float(n)

    def r(h):
        ac_lag = ((data[:n - h] - mean) * (data[h:] - mean)).sum() / float(n) / c0
        return round(ac_lag, 10)
    
    # calculate autocorrelation for different lags
    # x = np.arange(n) # Avoiding lag 0 calculation
    # ac = map(r, x)
    ac = r(lag)
    return ac


def generate_autocorr(alpha, lag_days, trading_minute, df:pd.DataFrame):
    df_final = pd.DataFrame({'lag': [i for i in range (lag_days*trading_minute)]})
    for j in range(alpha):
        #autocorrelation, volatility, and higher order comparison for the first few lags
        lst = []
        power = j + 1
        str = 'alpha={0}'.format(power)   
        #modify df for volatility
        #when power of autocorr = alpha, volatility is invsetigated

        if power == 1:
            df_chunks_mod = df.apply(lambda X: X**power)
        else:
            df_chunks_mod = df.apply(np.abs).apply(lambda X: X**power)


        for i in range (1, lag_days*trading_minute):
            AutoCorr = df_chunks_mod['return'].autocorr(lag=i)
            lst.append(AutoCorr)
        
        df_autocorr = pd.DataFrame({str: lst})
        df_final = pd.concat([df_final, df_autocorr], axis=1)

    return df_final
    

def main():
    period = 75 #days, sample size for investigation
    trading_minute = 240 
    alpha = 5 #autocorrelation power
    lag_days = 5
    
    #first clean df by removing first and last 5 minutes of each day
    #then create a timeseries object with df
    #loop this for every stock
    #use matplotlib to plot histogram
    frames = []
    keys = []
    corr = []
    for file in os.listdir(PATH):
        filename = os.fsdecode(file)
        if filename.endswith(".csv"): 
            temp_path = os.path.join(PATH, filename)
            temp_df = cleandata(csv_to_df(temp_path))
            frames.append(temp_df)
            keys.append(filename)

            #calculate autocorr
            temp_ts = TimeSeries(temp_df)
            combined = split_df(temp_ts, period)

            df_plot = generate_autocorr(alpha=alpha, lag_days=lag_days,
                         trading_minute=trading_minute, df=combined)
            corr.append(df_plot)
            #store autocorr data for every stock as a temporary dataframe

        else:
            pass
    
    df_all = pd.concat(frames, keys=keys)
    corr_all = pd.concat(corr, keys=keys)

    # print(df_all)
    # print(corr_all)
    # lag0 = corr_all.query("lag == 0")
    # print(lag0.mean(axis=0, numeric_only=True))

    #calculate mean, max, min for every lag
    df_plot = pd.DataFrame({'lag': [i for i in range (lag_days*trading_minute)]})
    df_max = pd.DataFrame({'lag': [i for i in range (lag_days*trading_minute)]})
    df_min = pd.DataFrame({'lag': [i for i in range (lag_days*trading_minute)]})

    for i in range (lag_days*trading_minute):
        lag = corr_all.query("lag == {0}".format(i))
        mean = lag.mean(axis=0, numeric_only=True)
        max = lag.max(axis=0, numeric_only=True)
        min = lag.min(axis=0, numeric_only=True)

        max_df = pd.DataFrame({'max': max}).transpose()
        min_df = pd.DataFrame({'min': min}).transpose()
        temp_df = pd.DataFrame({'mean': mean}).transpose()

        df_plot = pd.concat([df_plot, temp_df], axis=0)
        df_max = pd.concat([df_max, max_df], axis=0)
        df_min = pd.concat([df_min, min_df], axis=0)

    # print(df_plot)

    fig = px.line(df_plot, x='lag', y=df_plot.columns)
    px.line(df_plot, x="lag", y=df_plot.columns).update_traces(
    error_y={
        "type": "data",
        "symmetric": False,
        "array": df_max-df_plot,
        "arrayminus": df_plot - df_min,
    }
)
    fig.add_hline(y=math.sqrt((2*math.erf(0.95))/(period*trading_minute)), line_width=3, line_dash="dash", line_color="green")
    fig.add_hline(y=-math.sqrt((2*math.erf(0.95))/(period*trading_minute)), line_width=3, line_dash="dash", line_color="green")
    fig.show()

    # S1 = TimeSeries(csv_to_df(PATH))
    # fig = px.line(S1.truncate, x='date_time', y="return")
    # fig.show()

    S1 = TimeSeries(df=csv_to_df(os.path.join(PATH, '000063_SZ.csv')))
    #temp_df = S1.time_series.loc[~(S1.time_series==0).all(axis=1)]
    temp_df = S1.time_series
    fig = px.histogram(temp_df, x="return", histnorm='probability', 
                nbins=400,  marginal="rug", hover_data=temp_df.columns)


    fig.show()

    #fitting a curve, type can be normal or kde
    temp_array = temp_df['return'].values
    hist_data = [temp_array, temp_array]
    group_labels = ['Size 1', 'Size 2']

    # Create distplot with custom bin_size
    fig = ff.create_distplot(hist_data, group_labels, bin_size=[.0005, 0.0001], 
            curve_type='kde', histnorm='probability')
    fig.show()
    


    """
    #autocorrelation of entire dataset
    y=pd.plotting.autocorrelation_plot(S1.time_series)
    y.plot()
    plt.show()

    #autocorrelation of lag length = entire sample size
    x=pd.plotting.autocorrelation_plot(df_combined)
    x.plot()
    plt.show()
    """

    df_combined = split_df(S1, period)
    df_plot2 = generate_autocorr(alpha=alpha, lag_days=lag_days, trading_minute=trading_minute, df=df_combined)

    # df = pd.DataFrame({'corr': corr_lst, 'volatility': volatility_lst,'lag': idx})
    fig = px.line(df_plot2, x='lag', y=df_plot.columns)
    #confidence band
    fig.add_hline(y=math.sqrt((2*math.erf(0.95))/(period*trading_minute)), line_width=3, line_dash="dash", line_color="green")
    fig.add_hline(y=-math.sqrt((2*math.erf(0.95))/(period*trading_minute)), line_width=3, line_dash="dash", line_color="green")
    fig.show()


if __name__ == '__main__':
    main()





