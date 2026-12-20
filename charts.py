import json, pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from prep import load_clean, delivered, monthly
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':170})
a=json.load(open('answers.json'))
INK='#1b1b1b'; MUTED='#6b6b6b'; RED='#b3261e'; GREEN='#1e6b3a'; BLUE='#24436b'; AMBER='#b58119'
DATA='/downloads/kirana10/Kirana10_Round1_Dataset'
o=load_clean(); r=pd.read_csv(f'{DATA}/refunds.csv'); mk=pd.read_csv(f'{DATA}/marketing_spend.csv')
mk['month']=pd.to_datetime(mk.date_ist).dt.strftime('%Y-%m')
d=delivered(o,r); t=monthly(d,mk)

# 1 GMV vs CM per order
x=np.arange(len(t))
fig,ax=plt.subplots(figsize=(6.6,3.0))
ax.bar(x,t.gmv/1e7,color='#cfd8e3',label='GMV, ₹ crore (left)')
ax.set_ylabel('GMV, ₹ crore'); ax.set_xticks(x); ax.set_xticklabels([m[2:] for m in t.month])
ax2=ax.twinx(); ax2.spines['top'].set_visible(False)
ax2.plot(x,t.cm_po,'o-',color=RED,lw=1.6)
ax2.axhline(0,color=RED,lw=.6,ls=':')
ax2.set_ylabel('CM per delivered order, ₹',color=RED); ax2.tick_params(axis='y',colors=RED)
ax.set_title('GMV grew 82% while contribution margin per order fell to −₹70',loc='left',color=INK)
ax2.annotate('−₹70',(7,-69.92),xytext=(4.6,-45),color=RED,fontsize=8,arrowprops=dict(arrowstyle='-',color=RED,lw=.8))
fig.tight_layout(); fig.savefig('figs/01_gmv_cm.png'); plt.close(fig)

# 2 waterfall per order
b=a['bridge']
steps=[('Sep CM\nper order',None,b['cm']['sep']),
       ('Discount',-(b['discount']['delta']),None),
       ('Basket GMV\n(net of COGS)',-(b['gmv']['delta'])*(1-0.76),None),
       ('Delivery fee',-(b['delivery_fee']['delta']),None),
       ('Rider payout',-(b['rider']['delta']),None),
       ('Payment fee',-(-b['pg']['delta']),None),
       ('Refunds',-(-b['refund']['delta']),None),
       ('Nov CM\nper order',None,b['cm']['nov'])]
fig,ax=plt.subplots(figsize=(6.8,3.1))
run=0; xs=[]
for i,(lab,delta,absv) in enumerate(steps):
    if absv is not None:
        ax.bar(i,absv,color=(GREEN if absv>0 else RED) if i==0 else INK)
        run=absv; xs.append(absv)
    else:
        ax.bar(i,delta,bottom=run,color=(RED if delta<0 else GREEN))
        run=run+delta; xs.append(run)
ax.axhline(0,color=INK,lw=.8)
ax.set_xticks(range(len(steps))); ax.set_xticklabels([s[0] for s in steps],fontsize=7.5)
ax.set_ylabel('₹ per delivered order')
for i,(lab,delta,absv) in enumerate(steps):
    v=absv if absv is not None else delta
    off = 2 if v>0 else -2
    ax.annotate(f'{v:+.0f}' if absv is None else f'{v:.0f}',(i,(xs[i] if absv is not None else xs[i]) + (off if i==0 else 0)),
                ha='center',va=('bottom' if v>0 else 'top'),fontsize=7.5)
ax.set_title('Margin bridge, September to November 2026, ₹ per delivered order',loc='left')
fig.tight_layout(); fig.savefig('figs/02_bridge.png'); plt.close(fig)

# 3 discount per order + FEST50 share
d=pd.read_csv('/downloads/kirana10/Kirana10_Round1_Dataset/orders.csv').drop_duplicates()
d=d[~d.customer_id.str.startswith('QA')]; d=d[d.store_id!='S000']
d['ts']=pd.to_datetime(d.order_ts_utc,utc=True); d['ist']=d.ts.dt.tz_convert('Asia/Kolkata'); d['month']=d.ist.dt.strftime('%Y-%m')
d['paise']=(d.store_id.str.startswith('P'))&(d.ist.dt.tz_localize(None)>=pd.Timestamp('2026-09-15'))
for c in ['gmv','discount','delivery_fee']: d.loc[d.paise,c]=d.loc[d.paise,c]/100
dd=d[d.status=='delivered']
g=dd.groupby('month').agg(disc=('discount','mean'), fest=('coupon_code',lambda s:(s=='FEST50').mean()*100))
fig,ax=plt.subplots(figsize=(6.6,2.6))
ax.bar(range(len(g)),g.disc,color=BLUE)
ax.set_ylabel('₹ discount per order'); ax.set_xticks(range(len(g))); ax.set_xticklabels([m[2:] for m in g.index])
ax.set_title('Discount per order: ₹16 in September, ₹97 in November',loc='left')
for i,v in enumerate(g.disc): ax.annotate(f'{v:.0f}',(i,v),ha='center',va='bottom',fontsize=7.5)
fig.tight_layout(); fig.savefig('figs/03_discount.png'); plt.close(fig)

# 4 late share by month and B03 weekly
dd=dd.copy(); dd['late']=dd.delivered_minutes>dd.promised_minutes+5
lm=dd.groupby('month').late.mean()*100
fig,ax=plt.subplots(figsize=(6.6,2.6))
ax.plot(range(len(lm)),lm.values,'o-',color=RED)
ax.set_ylabel('% late'); ax.set_xticks(range(len(lm))); ax.set_xticklabels([m[2:] for m in lm.index])
ax.set_ylim(0,10)
for i,v in enumerate(lm.values): ax.annotate(f'{v:.1f}',(i,v),ha='center',va='bottom',fontsize=7.5)
ax.set_title('Late deliveries: 3% in spring, 8% once volume jumped',loc='left')
fig.tight_layout(); fig.savefig('figs/04_late.png'); plt.close(fig)

# 5 conversion by city: 4.9 vs 5.0
byc=a['A8_by_city']
fig,ax=plt.subplots(figsize=(6.6,2.7))
cities=[r['city'] for r in byc]; diffs=[r['diff_pp'] for r in byc]
ax.barh(cities,diffs,color=GREEN)
ax.axvline(0,color=INK,lw=.8)
ax.set_xlabel('percentage points, v5.0 minus v4.9 (within city)')
ax.set_title('v5.0 converts better in every city, yet overall conversion fell',loc='left')
for i,v in enumerate(diffs): ax.annotate(f'{v:+.2f}',(v,i),va='center',ha='left',fontsize=7.5)
fig.tight_layout(); fig.savefig('figs/05_versions.png'); plt.close(fig)

# 6 CAC by channel
cac=a['A10_cac']
fig,ax=plt.subplots(figsize=(6.0,2.3))
ks=list(cac.keys()); vs=[cac[k] for k in ks]
ax.barh(ks,vs,color=[GREEN if k=='referral' else (RED if k=='influencer' else BLUE) for k in ks])
ax.set_xscale('log'); ax.set_xlabel('₹ per signup, October 2026 (log scale)')
for i,v in enumerate(vs): ax.annotate(f'₹{v:,.0f}',(v,i),va='center',ha='left',fontsize=7.5)
ax.set_title('Influencer acquisition costs 32× referral',loc='left')
fig.tight_layout(); fig.savefig('figs/06_cac.png'); plt.close(fig)

# 7 refund ring
# 7 refund ring: item_missing refunds per customer, and rupees by month
rr=r.merge(d[['order_id','customer_id','rider_id']],on='order_id',how='inner')
rr['im']=rr.reason=='item_missing'
per=rr[rr.im].groupby('customer_id').size()
group=per[per>=10].index
ring=rr[rr.customer_id.isin(group)]
rest=rr[~rr.customer_id.isin(group)]
fig,ax=plt.subplots(figsize=(6.6,2.6))
mm=sorted(rr.order_id.map(d.set_index('order_id').month).dropna().unique())
ringm=ring.order_id.map(d.set_index('order_id').month); restm=rest.order_id.map(d.set_index('order_id').month)
ra=[ring.amount_inr[ringm==m].sum()/1e5 for m in mm]; rb=[rest.amount_inr[restm==m].sum()/1e5 for m in mm]
ax.bar(range(len(mm)),rb,color='#cfd8e3',label='all other accounts')
ax.bar(range(len(mm)),ra,bottom=rb,color=RED,label='the 126-account ring')
ax.set_xticks(range(len(mm))); ax.set_xticklabels([m[2:] for m in mm]); ax.set_ylabel('refunds, ₹ lakh')
ax.legend(frameon=False,fontsize=8)
ax.set_title('126 accounts take 58% of every refund rupee',loc='left')
fig.tight_layout(); fig.savefig('figs/07_refunds.png'); plt.close(fig)
print('charts written')
