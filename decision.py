"""Decision support: store-level breakeven, scenarios, refund sensitivity"""
import duckdb, json, pandas as pd
con = duckdb.connect('zippto.duckdb', read_only=True); df = lambda s: con.execute(s).df()
out = {}
st = df("""select s.city, s.store_id, count(o.order_id) night_orders, coalesce(sum(o.net_revenue-o.rider_cost-o.packaging_cost),0) var_cm
 from stores s left join order_margin o on o.store_id=s.store_id and o.is_night and o.since_launch where s.night_enabled group by 1,2 order by 1,2""")
st['store_cost']=56*2300.0; st['cm_after_store']=st.var_cm-st.store_cost; st['orders_per_night']=st.night_orders/56
st['breakeven_orders']=st.store_cost/(st.var_cm/st.night_orders)
out['stores']=st.round(1).to_dict('records'); print(st.round(1).to_string(index=False))
city = st.groupby('city')[['night_orders','var_cm','store_cost','cm_after_store']].sum(); print(city.round(0)); out['city']=city.round(0).reset_index().to_dict('records')
tot = city.sum(); out['total']=tot.round(0).to_dict(); print(tot)
# scenario A: stop free delivery -> fees back to 25 for the free arm (conservative: orders fall to control rate)
# scenario B: close night in Hyderabad+Gurugram
hg = city.loc[['Hyderabad','Gurugram']].sum(); out['close_HG_saving_8wk']=float(-hg.cm_after_store)
# scenario C: close stores with negative cm_after_store
neg = st[st.cm_after_store<0]; out['close_negative_stores']={'n':int(len(neg)),'saving_8wk':float(-neg.cm_after_store.sum())}
# refund sensitivity on night/day CM since launch
r = df("""select is_night, avg(cm) cm, avg(cm - 0.22*refund_amt) cm_ref22, avg(cm - refund_amt) cm_ref100, avg(refund_amt) refund_per_order from order_margin where since_launch group by 1""")
print(r); out['refund_sens']=r.to_dict('records')
# hour-level night view
h = df("select hr, count(*) n, avg(net_revenue-rider_cost-packaging_cost) var_cm from order_margin where is_night and since_launch group by 1 order by 1"); print(h); out['by_night_hour']=h.round(2).to_dict('records')
# arm view: total cm night incl. store cost by arm (store cost split pro-rata to orders)
json.dump(out, open('outputs/decision.json','w'), indent=1, default=float)

# ---- scenario: fee reinstated for everyone (all users behave like control arm) -> per city
u = pd.read_csv('outputs/experiment_user_level.csv')
rows=[]
for c, g in u.groupby('city'):
    ctrl = g[g.t==0]; scale = len(g)/len(ctrl)
    var_cm = ctrl.var_cm.sum()*scale; orders = ctrl.n_night.sum()*scale
    cost = 515200.0
    rows.append({'city':c,'orders_8wk':round(orders),'var_cm':round(var_cm),'store_cost':cost,'net':round(var_cm-cost),'cm_per_order':round((var_cm-cost)/orders,2),'orders_per_store_night':round(orders/4/56,1)})
sc = pd.DataFrame(rows); print(sc.to_string(index=False)); out['scenario_fee_reinstated']=sc.to_dict('records')
tot = sc[['orders_8wk','var_cm','store_cost','net']].sum(); print(tot); out['scenario_fee_reinstated_total']=tot.to_dict()
keep = sc[sc.city.isin(['Bengaluru','Mumbai'])][['var_cm','store_cost','net']].sum(); print('keep BLR+MUM, fee reinstated', keep.to_dict()); out['scenario_keep_BLR_MUM']=keep.to_dict()
cur = pd.DataFrame(out['city']).set_index('city'); out['current_total_net']=float(cur.cm_after_store.sum())
json.dump(out, open('outputs/decision.json','w'), indent=1, default=float)
