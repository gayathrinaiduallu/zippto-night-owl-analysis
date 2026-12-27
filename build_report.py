import json, duckdb, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
A=json.load(open('outputs/answers.json')); E=json.load(open('outputs/experiment.json')); D=json.load(open('outputs/decision.json')); B=json.load(open('outputs/bonus.json'))
R=lambda k:A[k]['result']
# ---------- charts
w=pd.DataFrame(E['weekly']); fig,ax=plt.subplots(figsize=(6.6,2.8))
ax.plot(w.week,w.lift_pct,marker='o',color='#c0392b'); ax.axhline(0,color='grey',lw=.8)
ax.set_xlabel('Week (9 = launch, 28 Sep)'); ax.set_ylabel('Lift in night orders/user (%)'); ax.set_title('Free-delivery lift fades to ~0 by week 16'); ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig('report/lift.png',dpi=170); plt.close()
c=pd.DataFrame(R('q07_cm_per_night_order_by_city')); fig,ax=plt.subplots(figsize=(6.6,2.8))
ax.bar(c.city,c.cm_per_night_order,color=['#c0392b' if v<0 else '#27ae60' for v in c.cm_per_night_order]); ax.axhline(0,color='k',lw=.8)
for i,v in enumerate(c.cm_per_night_order): ax.text(i,v-6 if v<0 else v+1,f'{v:.1f}',ha='center')
ax.set_title('Contribution margin per night order by city (Rs)'); plt.tight_layout(); plt.savefig('report/city.png',dpi=170); plt.close()
q6={r['period']:r for r in R('q06_cm_per_order_since_launch')}
fig,ax=plt.subplots(figsize=(6.6,2.8)); labs=['Net revenue','Rider','Packaging','Night store','Margin']
for off,p,col in [(-.2,'day','#2980b9'),(.2,'night','#c0392b')]:
    r=q6[p]; v=[r['net_rev'],-r['rider'],-r['packaging'],-r['night_store'],r['cm_per_order']]; ax.bar([i+off for i in range(5)],v,width=.4,label=p,color=col)
ax.set_xticks(range(5)); ax.set_xticklabels(labs); ax.axhline(0,color='k',lw=.8); ax.legend(); ax.set_title('Per-order margin build (Rs), since launch'); plt.tight_layout(); plt.savefig('report/bridge.png',dpi=170); plt.close()
# ---------- styles
ss=getSampleStyleSheet(); H1=ParagraphStyle('h1',parent=ss['Heading1'],fontSize=15,spaceAfter=4); H2=ParagraphStyle('h2',parent=ss['Heading2'],fontSize=11.5,spaceBefore=8,spaceAfter=3)
P=ParagraphStyle('p',parent=ss['BodyText'],fontSize=8.6,leading=11.2); S=ParagraphStyle('s',parent=P,fontSize=7.4,leading=9.2); 
def tbl(data,cw,fs=7.4):
    t=Table([[Paragraph(str(x),ParagraphStyle('c',parent=S,fontSize=fs,leading=fs+2)) for x in r] for r in data],colWidths=cw,repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eef5')),('GRID',(0,0),(-1,-1),.25,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),2),('BOTTOMPADDING',(0,0),(-1,-1),2)])); return t
f0=lambda x:f'{x:,.0f}'; e=E
conv,npu,vcm,aov=e['conversion_night'],e['night_orders_per_user'],e['var_margin_per_user_night'],e['night_aov']
tot=D['total']; fr=D['scenario_fee_reinstated']; keep=D['scenario_keep_BLR_MUM']
st=[]
# ================= PAGE 1: CFO MEMO
st+= [Paragraph('CFO memo: Zippto Night Owl (midnight to 4 AM delivery)',H1),
Paragraph('<b>Data:</b> 316,981 delivered orders after cleaning, 3 Aug to 22 Nov 2026; night launched 28 Sep (8 weeks, 56 nights, 16 night-enabled stores). All figures in INR.',P),
Paragraph('<b>Decision: do not scale nights as they stand. (1) End the free-delivery waiver now. (2) Pause night service in Hyderabad and Gurugram. (3) Keep Bengaluru and Mumbai on a 4-week probation with a hard gate: a city stays only if its night margin after store cost is at or above zero.</b> The CFO is right that nights currently lose money (Rs %s over 8 weeks); Growth is right that night demand is real and per-order economics are fine, but the habit claim is not supported by the data.'%f0(-tot['cm_after_store']),P),
Paragraph('Evidence',H2),
Paragraph('<b>1. Night orders earn money; night stores do not.</b> Each night order makes Rs %.1f before store cost (net revenue 113.7 less rider 58 and packaging 7), but the fixed cost of keeping 16 stores open all night (Rs 2,300 x 16 x 56 nights = Rs 20.6 lakh) is spread over only 29,343 orders. Result: <b>Rs %.1f per night order vs +Rs %.1f per day order</b>, a total of Rs -6.3 lakh. A store needs about 2,600 orders (47 a night) to break even; Bengaluru stores do 44-46, Mumbai 39-41, Hyderabad and Gurugram only 22-24. Hyderabad (-52.1 per order) and Gurugram (-50.7) lose Rs 5.3 lakh together; Bengaluru (-1.8) and Mumbai (-9.4) are close to break-even.'%(tot['var_cm']/tot['night_orders'],q6['night']['cm_per_order'],q6['day']['cm_per_order']),P),
Paragraph('<b>2. Free delivery buys a temporary, expensive lift.</b> In the randomised test (42,000 users, balanced), free delivery raised night orders per user by <b>%.1f%% (95%% CI %.1f to %.1f)</b>, but did not significantly change conversion (+%.1f pp, CI %.1f to +%.1f pp) or AOV (+Rs %.0f, CI %.0f to +%.0f). It cost <b>Rs %.1f of margin per assigned user (CI %.1f to %.1f)</b>, about Rs 2.6 lakh in 8 weeks, and the lift fell from about +37%% in week 9 to roughly 0 in week 16 (novelty effect, trend p<0.001).'%(npu['rel_lift_pct'],npu['rel_ci_lo'],npu['rel_ci_hi'],conv['diff']*100,conv['ci_lo']*100,conv['ci_hi']*100,aov['diff'],aov['ci'][0],aov['ci'][1],-vcm['diff'],-vcm['ci_hi'],-vcm['ci_lo']),P),
Paragraph('<b>3. No day-time halo, so no habit to pay for.</b> Customers who order at night do not order more by day afterwards (difference-in-differences %.3f orders/week, CI %.3f to +%.3f). Night is not building a wider habit; it is a separate, small (17%% of orders) demand pool.'%(B['day_orders']['did_day_orders_per_week'],B['day_orders']['did_ci'][0],B['day_orders']['did_ci'][1]),P),
Paragraph('What the decision is worth',H2),
Paragraph('If the fee returns (users behave like the control group) and only Bengaluru and Mumbai stay open, night margin after store cost moves from Rs -6.3 lakh to about <b>+Rs %.1f lakh per 8 weeks</b> (Bengaluru +%.2f lakh, Mumbai -0.06 lakh). Keeping Hyderabad and Gurugram would cost a further Rs 4.4 lakh even with the fee restored; they would need roughly double their current volume (about 47 orders per store-night) to break even.'%(keep['net']/1e5,fr[0]['net']/1e5),P),
Paragraph('Risks',H2),
Paragraph('<b>(a)</b> The "fee reinstated" figures assume everyone behaves like the control arm, which is an extrapolation and could differ at scale. <b>(b)</b> Mumbai is a coin flip (-0.7 per order in that scenario); the 4-week gate matters. <b>(c)</b> Only 8 weeks of data; the lift may still be moving. <b>(d)</b> Night refund rate is higher (2.72% of GMV vs 1.81% by day); counting refunds lowers night margin by a further Rs 3 to 13 per order. <b>(e)</b> Store cost is treated as fully night-specific and fixed per the cost sheet; cutting hours or stores per city (not tested here) is an alternative to closing a city. <b>(f)</b> Closing cities could hurt brand or daytime loyalty; the data shows no day-time halo, but a pause is reversible, so pause rather than exit.',P),
PageBreak()]
# ================= PAGE 2+: Full report
st+= [Paragraph('Full analysis',H1),Paragraph('Repo: SQL, Python and dashboard data are in the repository; every number below is produced by <i>run_all.py</i>, <i>experiment.py</i>, <i>bonus.py</i> and <i>decision.py</i>.',P),
Paragraph('1. Data quality (M1)',H2)]
dq=[['Issue','Rows affected','Fix','Before to after'],
['Duplicate order_id rows','3,702 (1,547 logged by both app and legacy_pos, 2,155 repeated in the same system)','Keep one row per order_id, prefer app copy; confirmed the pairs match exactly once timestamps are in IST','340,249 to 336,547'],
['Test orders (C_TEST_QA, T-ids, gmv Rs 1)','917 raw; 900 remain after de-duplication','Removed','336,547 to 335,647'],
['City spellings (13 variants incl. Bombay, BLR, Hyd, Gurgaon, trailing spaces)','102,359 rows with a non-canonical spelling','Mapped to 4 cities (lower + trim); 0 unmapped','13 to 4 distinct cities'],
['UTC vs IST timestamps','102,224 raw rows (all legacy_pos, "Z" suffix); 17,710 of them move across the 04:00 night boundary when converted','Add 5h30m to legacy_pos rows','All timestamps IST'],
['Refunds as negative rows (order_id ends "-R")','10,128 raw; 10,005 after de-duplication; all link to a delivered original','Separated into a refunds table; amount attributed to the original order\'s time and city','Not counted as orders'],
['Cancelled orders','8,661 (after de-dup, tests removed)','Excluded from delivered orders','335,647 to 316,981 delivered (plus 10,005 refund rows)'],
['Hours 04:00-06:00','0 orders in the data','Noted, no action (store closed)','n/a']]
st+=[tbl(dq,[34*mm,55*mm,55*mm,30*mm]),Spacer(1,3),Paragraph('Why UTC matters: ignoring the conversion would put 17,710 orders in the wrong night/day bucket (about 5.6% of delivered orders) and distort every night metric.',S),
Paragraph('2. Unit economics (M2)',H2),
Paragraph('Net revenue = 22%% x (GMV - discount) + delivery fee. Contribution margin = net revenue - rider cost (by hour, Rs 58 at night) - packaging (Rs 7) - night store cost (Rs 2,300 per night-enabled store per night, 56 nights x 4 stores per city, allocated over that city\'s night orders including store-nights with no orders). Refunds are not deducted in the headline margin (the question definition); sensitivity: deducting 22%% of refunded GMV gives night -24.4 and day +94.9; deducting the full refund gives night -34.4 and day +86.8.',P),
Image('report/bridge.png',width=150*mm,height=63*mm),Image('report/city.png',width=150*mm,height=63*mm)]
hb=pd.DataFrame(duckdb.connect('zippto.duckdb',read_only=True).execute("select hour_band, city, count(*) n, avg(gmv) aov, avg(net_revenue) rev, avg(cm) cm from order_margin where since_launch group by 1,2 order by 1,2").df())
pv=hb.pivot(index='hour_band',columns='city',values='cm').round(1).reset_index()
st+=[Paragraph('Margin per order by hour band and city (Rs, since launch)',S),tbl([list(pv.columns)]+pv.astype(str).values.tolist(),[40*mm,30*mm,30*mm,30*mm,30*mm]),
Paragraph('Day bands earn Rs 94-99 per order in every city. The night loss is entirely the fixed store cost plus a Rs 24 higher rider cost; before store cost, night orders are positive (Rs 48.7).',S),PageBreak()]
# answers table
st+=[Paragraph('3. The 12 questions (M3)',H2)]
q2=R('q02_net_gmv_by_city_since_launch'); q4={r['period']:r['aov_gmv'] for r in R('q04_aov_night_vs_day_since_launch')}; q5={r['period']:r['on_time_pct'] for r in R('q05_on_time_pct_since_launch')}; q9={r['period']:r['refund_rate_pct'] for r in R('q09_refund_rate_pct_of_gmv')}; q12={r['experiment_group']:r for r in R('q12_night_orders_per_assigned_user')}
ans=[['#','Question','Answer','Query (sql/03_questions.sql)'],
['1','Delivered orders after cleaning','316,981','q01'],
['2','Net GMV by city since launch (rank)','; '.join(f"{r['rnk']}. {r['city']} Rs {r['net_gmv']:,.0f}" for r in q2),'q02'],
['3','Night share of orders since launch','16.89% (29,343 of 173,726)','q03'],
['4','AOV night / day','Night Rs %.2f / Day Rs %.2f'%(q4['night'],q4['day']),'q04'],
['5','On-time % night / day','Night %.2f%% / Day %.2f%%'%(q5['night'],q5['day']),'q05'],
['6','Contribution margin per order night / day','Night Rs %.2f / Day Rs %.2f'%(q6['night']['cm_per_order'],q6['day']['cm_per_order']),'q06'],
['7','City with most negative night margin per order','Hyderabad (Rs -52.14); Gurugram -50.65, Mumbai -9.41, Bengaluru -1.77','q07'],
['8','Night repeat rate','85.72% (7,687 of 8,968 night customers)','q08'],
['9','Refund rate (refunded GMV / GMV) night / day','Night %.2f%% / Day %.2f%%'%(q9['night'],q9['day']),'q09'],
['10','Duplicate rows removed','3,702','q10'],
['11','Raw rows stamped UTC','102,224','q11'],
['12','Night orders per assigned user, free vs control','Free %.4f vs control %.4f; lift +%.2f%%'%(q12['free_delivery']['night_orders_per_user'],q12['control']['night_orders_per_user'],100*(q12['free_delivery']['night_orders_per_user']/q12['control']['night_orders_per_user']-1)),'q12']]
st+=[tbl(ans,[8*mm,55*mm,85*mm,26*mm],7.6),Spacer(1,3),Paragraph('Definitions: night = 00:00-04:00 IST; since launch = on or after 28 Sep 2026 IST; refunds are attributed to the original order\'s time and city; on-time = delivered minutes at or below promised minutes. Q6 and Q7 include store cost for all 56 store-nights.',S),
Paragraph('4. Experiment readout (M4)',H2),
Paragraph('<b>Randomisation:</b> 21,098 free-delivery vs 20,902 control (sample-ratio test p=%.2f); city mix balanced (p=%.2f); pre-launch day orders per user balanced (3.41 vs 3.41, p=%.2f). Signup tenure differs slightly (253.6 vs 256.6 days, p=%.3f). I treated this as a flag, not noise, and re-estimated every outcome with covariate adjustment (tenure, pre-launch orders, city); results are unchanged (night orders per user +%.4f, CI %.3f to %.3f). Compliance: every night order in the free group had a Rs 0 fee and every control night order Rs 25.'%(e['srm']['chi2_p'],e['balance_city_p'],e['balance_pre_orders']['p'],e['balance_signup_days']['p'],e['adjusted']['n_night']['coef'],e['adjusted']['n_night']['ci'][0],e['adjusted']['n_night']['ci'][1]),P)]
ex=[['Metric (night, since launch)','Free delivery','Control','Difference (95% CI)','p'],
['Conversion (assigned users with 1+ night order)','%.2f%%'%(100*conv['free']),'%.2f%%'%(100*conv['control']),'+%.2f pp (%.2f to +%.2f)'%(conv['diff']*100,conv['ci_lo']*100,conv['ci_hi']*100),'%.2f'%conv['p']],
['Night orders per assigned user','%.4f'%npu['free'],'%.4f'%npu['control'],'+%.4f (%.3f to %.3f); lift +%.1f%% (%.1f to %.1f)'%(npu['diff'],npu['ci_lo'],npu['ci_hi'],npu['rel_lift_pct'],npu['rel_ci_lo'],npu['rel_ci_hi']),'<0.001'],
['Orders per converting user','%.2f'%e['orders_per_converter']['free'],'%.2f'%e['orders_per_converter']['control'],'+%.2f'%(e['orders_per_converter']['free']-e['orders_per_converter']['control']),'<0.001'],
['Night AOV (Rs, customer-clustered)','%.1f'%aov['free'],'%.1f'%aov['control'],'+%.1f (%.1f to +%.1f)'%(aov['diff'],aov['ci'][0],aov['ci'][1]),'%.2f'%aov['p']],
['Margin per assigned user, before store cost (Rs)','%.2f'%vcm['free'],'%.2f'%vcm['control'],'%.2f (%.2f to %.2f)'%(vcm['diff'],vcm['ci_lo'],vcm['ci_hi']),'<0.001'],
['Day orders per user since launch','%.3f'%e['day_orders_per_user_postlaunch']['free'],'%.3f'%e['day_orders_per_user_postlaunch']['control'],'+%.3f (%.3f to +%.3f)'%(e['day_orders_per_user_postlaunch']['diff'],e['day_orders_per_user_postlaunch']['ci_lo'],e['day_orders_per_user_postlaunch']['ci_hi']),'%.2f'%e['day_orders_per_user_postlaunch']['p']]]
st+=[Spacer(1,3),tbl(ex,[56*mm,22*mm,22*mm,60*mm,14*mm],7.4),
Paragraph('<b>Reading:</b> free delivery makes existing night users order more often (orders per converter 3.47 vs 3.07) but does not bring in more night users (conversion difference not distinguishable from zero; the test could detect only about 1.1 pp). Each extra order is bought with Rs 25 of waived fee on <i>every</i> free-group night order, so margin per user falls by Rs 12.5.',P),
Image('report/lift.png',width=150*mm,height=63*mm),
Paragraph('<b>Novelty effect:</b> weekly lift is +36.6%% (week 9), +27.2%%, +12.0%%, +14.4%%, +10.2%%, +12.5%%, +7.5%% and %.1f%% (week 16). Mean lift is %.1f%% in weeks 9-12 and %.1f%% in weeks 13-16; the group x week interaction is %.4f orders/user/week (CI %.4f to %.4f). <b>Could the result be wrong?</b> Plausible ways: (i) the fade is still going, so the 8-week average overstates any long-run effect; (ii) we measure assigned users only, so any substitution from day orders would show in day orders/user (none seen); (iii) many cuts were examined (city, week), so single-city p-values (e.g. Hyderabad p=0.056) should not be over-read; (iv) the tenure imbalance was checked but a hidden imbalance cannot be excluded, though adjusted and raw estimates agree to 3 decimals.'%(w.lift_pct.iloc[-1],e['half_split']['first4_lift_pct'],e['half_split']['last4_lift_pct'],e['novelty_trend']['t_k_coef'],e['novelty_trend']['ci'][0],e['novelty_trend']['ci'][1]),P),
Paragraph('5. Dashboard (M5)',H2),
Paragraph('Streamlit app (dashboard/app.py) on the cleaned order-level data. KPIs: orders, GMV, AOV, margin per order, repeat rate, on-time %. Filters: city, hour band, week, experiment group. Drill-down: city to store to weekly store trend, hour of day, raw-row download. Its totals reconcile with the SQL answers (e.g. night filter: 29,343 orders, margin -21.5, repeat 85.7%, on-time 80.3%).',P),
Paragraph('6. Bonus',H2),
Paragraph('<b>Do night users order more by day?</b> No. In the control arm, 4,426 night users went from 0.432 to 0.427 day orders per week; others from 0.425 to 0.428. Difference-in-differences %.3f per week (CI %.3f to +%.3f).  <b>4-week night demand forecast</b> (damped-trend smoothing on 8 weekly totals): weeks 17-20 about %s orders per week (80%% interval roughly 3,280 to 3,630 widening with horizon). Ending free delivery for everyone at the control arm rate implies about 3,441 per week, so withdrawing the waiver costs only about 1-2%% of volume.'%(B['day_orders']['did_day_orders_per_week'],B['day_orders']['did_ci'][0],B['day_orders']['did_ci'][1],', '.join(f"{b['forecast_orders']:,.0f}" for b in B['forecast']['base'])),P),
Paragraph('7. AI judgment (M7)',H2),
Paragraph('<b>Where AI helped:</b> Claude was used to profile the raw files, write the DuckDB cleaning SQL, the margin model, the experiment statistics, the Streamlit dashboard and a first draft of this report. <b>How I checked it:</b> reconciled every figure two ways (SQL answers vs dashboard vs experiment script), confirmed pairs of duplicates match once timestamps are in IST, and sanity-checked the margin build by hand (113.7 - 58 - 7 - 70.2 = -21.5). <b>Where it was wrong (three real cases):</b> (1) After seeing the first few duplicate pairs, the AI assumed duplicates were app-versus-legacy double logging; the data showed only 1,547 of 3,702 are, and 2,155 repeat within one system, which changes how the fix is described, not the count. (2) The city mapping lowered but did not trim strings, so "bengaluru " and "hyderabad " (trailing space) would have become NULL cities (about 20,665 rows); caught by a null-city check. (3) The weekly bucketing used <i>cast(days/7 as int)</i>, and DuckDB divides as float so this rounds instead of floors, creating a spurious week 17 and shifting the novelty curve; caught because the data cannot contain a week 17. All three were fixed and the pipeline re-run.',P)]
SimpleDocTemplate('report/Zippto_Night_Owl_Report.pdf',pagesize=A4,leftMargin=16*mm,rightMargin=16*mm,topMargin=14*mm,bottomMargin=14*mm,title='Zippto Night Owl: report and CFO memo').build(st)
print('ok')
