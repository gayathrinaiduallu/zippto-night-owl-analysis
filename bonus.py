"""Bonus: (1) do night users order more by day? (2) 4-week night demand forecast"""
import duckdb, json, numpy as np, pandas as pd
from scipy import stats
from statsmodels.tsa.holtwinters import ExponentialSmoothing
con = duckdb.connect('zippto.duckdb', read_only=True); df = lambda s: con.execute(s).df()
out = {}
# (1) Night users vs non-night users: day orders per week, pre vs post launch (all assigned users, control arm only to avoid fee-waiver effect)
u = pd.read_csv('outputs/experiment_user_level.csv')
pre = df("select customer_id, count(*) n from orders where not is_night and not since_launch group by 1").rename(columns={'n':'pre_day'})
post = df("select customer_id, count(*) n from orders where not is_night and since_launch group by 1").rename(columns={'n':'post_day'})
x = u.merge(pre,on='customer_id',how='left').merge(post,on='customer_id',how='left').fillna({'pre_day':0,'post_day':0})
x['pre_wk']=x.pre_day/8; x['post_wk']=x.post_day/8
c = x[x.t==0].copy(); c['night_user']=c.n_night>0
g = c.groupby('night_user')[['pre_wk','post_wk']].mean(); g['change']=g.post_wk-g.pre_wk
# DiD with bootstrap CI
rng=np.random.default_rng(3); a=c[c.night_user]; b=c[~c.night_user]
def did(a,b): return (a.post_wk.mean()-a.pre_wk.mean())-(b.post_wk.mean()-b.pre_wk.mean())
bs=[did(a.sample(len(a),replace=True,random_state=int(rng.integers(1e9))),b.sample(len(b),replace=True,random_state=int(rng.integers(1e9)))) for _ in range(500)]
out['day_orders'] = {'table':g.round(4).reset_index().to_dict('records'),'did_day_orders_per_week':did(a,b),'did_ci':[float(np.percentile(bs,2.5)),float(np.percentile(bs,97.5))],
   'n_night_users_control':int(len(a)),'n_other_control':int(len(b))}
# (2) Forecast: weekly night orders (weeks 9-16), total and by arm, next 4 weeks (17-20)
w = df("""select (date_diff('day', date '2026-09-28', d)//7)+9 wk, city, count(*) n from orders where is_night and since_launch group by 1,2 order by 1""")
tot = w.groupby('wk').n.sum(); 
m = ExponentialSmoothing(tot.values.astype(float), trend='add', damped_trend=True, initialization_method='estimated').fit()
fc = m.forecast(4); resid = tot.values - m.fittedvalues; sd = resid.std(ddof=2)
base = pd.DataFrame({'week':range(17,21),'forecast_orders':fc.round(0),'lo80':(fc-1.28*sd*np.sqrt(np.arange(1,5))).round(0),'hi80':(fc+1.28*sd*np.sqrt(np.arange(1,5))).round(0)})
# scenario: free delivery rolled out to everyone vs withdrawn (control rate). Arm mix: current weekly rate per user.
arm = df("select e.experiment_group g, (date_diff('day', date '2026-09-28', o.d)//7)+9 wk, count(*) n from orders o join read_csv('data_raw/experiment_assignment.csv',header=true) e using(customer_id) where o.is_night and o.since_launch group by 1,2")
last4 = arm[arm.wk>=13].groupby('g').n.sum()/4; usersg = {'control':20902,'free_delivery':21098}
rate = {g:last4[g]/usersg[g] for g in usersg}
scen = {'status_quo_forecast': base.forecast_orders.tolist(),
        'end_free_delivery_all_at_control_rate': [round(rate['control']*42000)]*4,
        'free_delivery_for_all_at_recent_free_rate': [round(rate['free_delivery']*42000)]*4}
out['forecast'] = {'weekly_history':tot.reset_index().rename(columns={'n':'orders'}).to_dict('records'),'base':base.to_dict('records'),'scenarios':scen,'rate_last4_per_user':rate,'note':'Sample users = 42,000 assigned; scenario figures are for assigned-user base only (ex non-experiment customers).'}
json.dump(out, open('outputs/bonus.json','w'), indent=1, default=float)
print(json.dumps(out['day_orders'],indent=1,default=float)); print(base.to_string(index=False)); print(tot.to_string()); print(rate, scen)
