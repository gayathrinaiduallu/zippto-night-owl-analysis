"""M4 experiment readout. Run after run_all.py (needs zippto.duckdb)."""
import duckdb, json, numpy as np, pandas as pd
from scipy import stats
import statsmodels.api as sm
con = duckdb.connect('zippto.duckdb', read_only=True)
df = lambda s: con.execute(s).df()
out = {}
e = df("""select e.customer_id, e.experiment_group g, c.city, c.signup_date from read_csv('data_raw/experiment_assignment.csv',header=true) e
          join read_csv('data_raw/customers.csv',header=true) c using(customer_id)""")
e['t'] = (e.g=='free_delivery').astype(int)
n1, n0 = e.t.sum(), (1-e.t).sum()

# ---- 1. randomisation checks
srm = stats.chisquare([n1, n0]); out['srm'] = {'n_free':int(n1),'n_control':int(n0),'chi2_p':float(srm.pvalue)}
ct = pd.crosstab(e.city, e.g); out['balance_city_p'] = float(stats.chi2_contingency(ct)[1]); out['city_table']=ct.to_dict()
e['signup_days'] = (pd.Timestamp('2026-09-28') - pd.to_datetime(e.signup_date)).dt.days
out['balance_signup_days'] = {'mean_free':float(e[e.t==1].signup_days.mean()),'mean_ctrl':float(e[e.t==0].signup_days.mean()),'p':float(stats.ttest_ind(e[e.t==1].signup_days,e[e.t==0].signup_days).pvalue)}
pre = df("""select customer_id, count(*) filter (where not is_night) pre_orders, sum(gmv) pre_gmv from orders where not since_launch group by 1""")
e = e.merge(pre, on='customer_id', how='left').fillna({'pre_orders':0,'pre_gmv':0})
out['balance_pre_orders'] = {'mean_free':float(e[e.t==1].pre_orders.mean()),'mean_ctrl':float(e[e.t==0].pre_orders.mean()),'p':float(stats.ttest_ind(e[e.t==1].pre_orders,e[e.t==0].pre_orders).pvalue)}

# ---- 2. post-launch user-level outcomes (night)
u = df("""select customer_id, count(*) n_night, sum(gmv) night_gmv,
       sum(net_revenue - rider_cost - packaging_cost) var_cm, sum(delivery_fee) fees
       from order_margin where is_night and since_launch group by 1""")
e = e.merge(u, on='customer_id', how='left').fillna({'n_night':0,'night_gmv':0,'var_cm':0,'fees':0})
day = df("select customer_id, count(*) n_day from orders where not is_night and since_launch group by 1")
e = e.merge(day, on='customer_id', how='left').fillna({'n_day':0})
e['conv'] = (e.n_night>0).astype(int)

def diff(col, name, rel=True):
    a, b = e[e.t==1][col], e[e.t==0][col]
    d = a.mean()-b.mean(); se = np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
    p = 2*(1-stats.norm.cdf(abs(d/se)))
    # relative lift CI via bootstrap
    rng = np.random.default_rng(7); bs=[]
    av, bv = a.values, b.values
    for _ in range(2000):
        bs.append(rng.choice(av,len(av)).mean()/rng.choice(bv,len(bv)).mean()-1)
    r = {'free':float(a.mean()),'control':float(b.mean()),'diff':float(d),'ci_lo':float(d-1.96*se),'ci_hi':float(d+1.96*se),'p':float(p),
         'rel_lift_pct':float(100*(a.mean()/b.mean()-1)),'rel_ci_lo':float(100*np.percentile(bs,2.5)),'rel_ci_hi':float(100*np.percentile(bs,97.5))}
    out[name]=r; return r
diff('conv','conversion_night'); diff('n_night','night_orders_per_user'); diff('var_cm','var_margin_per_user_night')
diff('n_day','day_orders_per_user_postlaunch')
# per-converter frequency
c = e[e.conv==1]; a,b = c[c.t==1].n_night, c[c.t==0].n_night
out['orders_per_converter'] = {'free':float(a.mean()),'control':float(b.mean()),'p':float(stats.ttest_ind(a,b,equal_var=False).pvalue)}
# AOV at order level, cluster-robust by customer
o = df("select o.customer_id, gmv, cm, net_revenue-rider_cost-packaging_cost var_cm, delivery_fee, promo_code from order_margin o where is_night and since_launch")
o = o.merge(e[['customer_id','t']], on='customer_id')
X = sm.add_constant(o.t.astype(float))
m = sm.OLS(o.gmv, X).fit(cov_type='cluster', cov_kwds={'groups': o.customer_id.astype('category').cat.codes})
out['night_aov'] = {'free':float(o[o.t==1].gmv.mean()),'control':float(o[o.t==0].gmv.mean()),'diff':float(m.params['t']),'ci':[float(x) for x in m.conf_int().loc['t']],'p':float(m.pvalues['t'])}
m2 = sm.OLS(o.var_cm, X).fit(cov_type='cluster', cov_kwds={'groups': o.customer_id.astype('category').cat.codes})
out['night_var_cm_per_order'] = {'free':float(o[o.t==1].var_cm.mean()),'control':float(o[o.t==0].var_cm.mean()),'diff':float(m2.params['t']),'ci':[float(x) for x in m2.conf_int().loc['t']],'p':float(m2.pvalues['t'])}
out['night_fee_compliance'] = o.groupby('t').delivery_fee.value_counts().unstack().fillna(0).to_dict()
out['night_promo_by_group'] = o.groupby('t').promo_code.apply(lambda s: s.notna().mean()).to_dict()

# ---- 2b. covariate-adjusted (guards against the signup-tenure imbalance)
Xa = pd.get_dummies(e[['t','signup_days','pre_orders','city']], columns=['city'], drop_first=True).astype(float); Xa = sm.add_constant(Xa)
adj = {}
for col in ['n_night','conv','var_cm']:
    ma = sm.OLS(e[col], Xa).fit(cov_type='HC1'); adj[col] = {'coef':float(ma.params['t']),'ci':[float(x) for x in ma.conf_int().loc['t']],'p':float(ma.pvalues['t'])}
out['adjusted'] = adj

# ---- 3. incremental economics (fixed store cost identical across arms, so excluded)
extra_orders_per_user = out['night_orders_per_user']['diff']
fee_forgone_per_user = float(e[e.t==0].fees.mean() - e[e.t==1].fees.mean())  # fee revenue given up per assigned user
out['econ'] = {'extra_orders_per_user':extra_orders_per_user, 'var_cm_per_user_diff':out['var_margin_per_user_night']['diff'], 'fee_forgone_per_user':fee_forgone_per_user,
  'users_free':int(n1), 'total_var_cm_effect_inr': float(out['var_margin_per_user_night']['diff']*n1),
  'total_var_cm_effect_ci_inr':[float(out['var_margin_per_user_night']['ci_lo']*n1), float(out['var_margin_per_user_night']['ci_hi']*n1)]}

# ---- 4. novelty: weekly night orders per assigned user by group
wk = df("select customer_id, (date_diff('day', date '2026-09-28', d)//7)+9 as wk, count(*) n from orders where is_night and since_launch group by 1,2")
rows=[]
for w in sorted(wk.wk.unique()):
    s = wk[wk.wk==w].merge(e[['customer_id','t']], on='customer_id')
    a = np.zeros(n1); a[:(s.t==1).sum()] = s[s.t==1].n.values
    b = np.zeros(n0); b[:(s.t==0).sum()] = s[s.t==0].n.values
    d = a.mean()-b.mean(); se=np.sqrt(a.var(ddof=1)/n1+b.var(ddof=1)/n0)
    rows.append({'week':int(w),'free':a.mean(),'control':b.mean(),'lift_pct':100*(a.mean()/b.mean()-1),'diff':d,'ci_lo':d-1.96*se,'ci_hi':d+1.96*se,'rel_lo':100*((a.mean()-1.96*np.sqrt(a.var(ddof=1)/n1))/(b.mean()+1.96*np.sqrt(b.var(ddof=1)/n0))-1) if False else None})
wkdf = pd.DataFrame(rows).drop(columns='rel_lo'); out['weekly']=wkdf.round(4).to_dict('records')
# trend test: user-week panel, OLS with week x treatment, cluster by user
panel = e[['customer_id','t']].merge(pd.DataFrame({'wk':sorted(wk.wk.unique())}), how='cross').merge(wk, on=['customer_id','wk'], how='left').fillna({'n':0})
panel['k'] = panel.wk-9
Xp = sm.add_constant(pd.DataFrame({'t':panel.t,'k':panel.k,'t_k':panel.t*panel.k}).astype(float))
mp = sm.OLS(panel.n, Xp).fit(cov_type='cluster', cov_kwds={'groups': panel.customer_id.astype('category').cat.codes})
out['novelty_trend'] = {'t_k_coef':float(mp.params['t_k']),'ci':[float(x) for x in mp.conf_int().loc['t_k']],'p':float(mp.pvalues['t_k']),'t_coef_week9':float(mp.params['t'])}
first, last = wkdf.iloc[:4], wkdf.iloc[4:]
out['half_split'] = {'first4_lift_pct':float(100*(first.free.mean()/first.control.mean()-1)),'last4_lift_pct':float(100*(last.free.mean()/last.control.mean()-1))}

# ---- 5. heterogeneity by city
rows=[]
for city, s in e.groupby('city'):
    a,b = s[s.t==1].n_night, s[s.t==0].n_night
    vc_a, vc_b = s[s.t==1].var_cm, s[s.t==0].var_cm
    rows.append({'city':city,'users':len(s),'free_orders_pu':a.mean(),'ctrl_orders_pu':b.mean(),'lift_pct':100*(a.mean()/b.mean()-1),'p':stats.ttest_ind(a,b,equal_var=False).pvalue,
                 'var_cm_diff_pu':vc_a.mean()-vc_b.mean()})
out['by_city']=pd.DataFrame(rows).round(4).to_dict('records')
# minimum detectable effect on conversion
p0 = e[e.t==0].conv.mean(); out['mde_conv_pp'] = float(2.8*np.sqrt(2*p0*(1-p0)/min(n1,n0))*100)
json.dump(out, open('outputs/experiment.json','w'), indent=1, default=float)
e.to_csv('outputs/experiment_user_level.csv', index=False)
print(json.dumps({k:v for k,v in out.items() if k not in ('weekly','city_table')}, indent=1, default=float)); print(wkdf.round(3).to_string())
