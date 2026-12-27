import streamlit as st, pandas as pd, plotly.express as px, pathlib
st.set_page_config(page_title="Zippto Night Owl", layout="wide")
@st.cache_data
def load():
    p = pathlib.Path(__file__).parent / "orders_dash.parquet"
    return pd.read_parquet(p)
df = load()
st.title("Zippto Night Owl: are late-night orders making money?")
st.caption("Cleaned delivered orders (316,981). Night = 00:00-04:00 IST. Margin = 22% x (GMV - discount) + delivery fee - rider - packaging - night store cost (allocated over each city's night orders since launch; store cost applies only to post-launch night orders).")

with st.sidebar:
    st.header("Filters")
    cities = st.multiselect("City", sorted(df.city.unique()), default=sorted(df.city.unique()))
    bands = st.multiselect("Hour band", ["Night 00-04","Morning 06-12","Afternoon 12-17","Evening 17-21","Late 21-24"], default=["Night 00-04","Morning 06-12","Afternoon 12-17","Evening 17-21","Late 21-24"])
    wmin, wmax = int(df.week.min()), int(df.week.max())
    weeks = st.slider("Week (1 = 3 Aug; night launch = week 9)", wmin, wmax, (wmin, wmax))
    groups = st.multiselect("Experiment group", ["free_delivery","control"], default=["free_delivery","control"])
    st.caption("Experiment filter applies to customers assigned at launch; it is meaningful for weeks 9+ (the experiment started 28 Sep).")

f = df[df.city.isin(cities) & df.hour_band.isin(bands) & df.week.between(*weeks) & df.experiment_group.isin(groups)]
if f.empty: st.warning("No orders match the filters."); st.stop()

def kpis(x):
    cust = x.groupby("customer_id").size()
    return dict(orders=len(x), gmv=x.gmv.sum(), aov=x.gmv.mean(), cm=x.cm.mean(),
                repeat=(cust>=2).mean()*100, ontime=x.on_time.mean()*100, refund=x.refund_amt.sum()/x.gmv.sum()*100)
k = kpis(f)
c = st.columns(6)
c[0].metric("Orders", f"{k['orders']:,}"); c[1].metric("GMV (Rs M)", f"{k['gmv']/1e6:,.2f}")
c[2].metric("AOV (Rs)", f"{k['aov']:,.0f}"); c[3].metric("Margin / order (Rs)", f"{k['cm']:,.1f}")
c[4].metric("Repeat rate %", f"{k['repeat']:.1f}"); c[5].metric("On-time %", f"{k['ontime']:.1f}")
st.caption(f"Repeat rate = share of customers in the filtered selection with 2+ orders. Refund rate in this selection: {k['refund']:.2f}% of GMV.")

tab1, tab2, tab3, tab4 = st.tabs(["Trend", "Night vs day by city", "Drill-down: stores & hours", "Raw slice"])
with tab1:
    g = f.groupby(["week","is_night"]).agg(orders=("order_id","count"), gmv=("gmv","sum"), cm=("cm","mean"), ontime=("on_time","mean")).reset_index()
    g["period"] = g.is_night.map({True:"Night",False:"Day"})
    a,b = st.columns(2)
    a.plotly_chart(px.line(g, x="week", y="orders", color="period", markers=True, title="Orders per week"), width="stretch")
    b.plotly_chart(px.line(g, x="week", y="cm", color="period", markers=True, title="Margin per order (Rs)"), width="stretch")
    g["ontime"] *= 100
    a,b = st.columns(2)
    a.plotly_chart(px.line(g, x="week", y="gmv", color="period", markers=True, title="GMV per week (Rs)"), width="stretch")
    b.plotly_chart(px.line(g, x="week", y="ontime", color="period", markers=True, title="On-time %"), width="stretch")
with tab2:
    t = f.groupby(["city","is_night"]).agg(orders=("order_id","count"), aov=("gmv","mean"), cm=("cm","mean"), ontime=("on_time","mean")).reset_index()
    t["period"] = t.is_night.map({True:"Night",False:"Day"}); t["ontime"] = (t.ontime*100).round(1)
    st.plotly_chart(px.bar(t, x="city", y="cm", color="period", barmode="group", title="Margin per order by city (Rs)"), width="stretch")
    st.dataframe(t.drop(columns="is_night").round(2), width="stretch")
    st.caption("Night margin includes the Rs 2,300 per store per night cost (4 night stores x 56 nights per city), spread over that city's night orders.")
with tab3:
    s = f.groupby(["city","store_id"]).agg(orders=("order_id","count"), gmv=("gmv","sum"), cm_per_order=("cm","mean"), cm_total=("cm","sum")).reset_index().sort_values("cm_total")
    st.subheader("By store (drill-down)"); st.dataframe(s.round(1), width="stretch")
    h = f.groupby("hr").agg(orders=("order_id","count"), cm=("cm","mean")).reset_index()
    st.plotly_chart(px.bar(h, x="hr", y="orders", title="Orders by hour of day (IST)"), width="stretch")
    pick = st.selectbox("Drill into a store's weekly trend", s.store_id.tolist())
    w = f[f.store_id==pick].groupby("week").agg(orders=("order_id","count"), cm=("cm","mean")).reset_index()
    st.plotly_chart(px.line(w, x="week", y=["orders"], markers=True, title=f"{pick}: orders per week"), width="stretch")
with tab4:
    st.dataframe(f.head(1000), width="stretch")
    st.download_button("Download filtered orders (CSV)", f.to_csv(index=False), "filtered_orders.csv")
