"""Shared loader used by charts.py and the dashboard build: returns tidy monthly tables."""
import os, pandas as pd, numpy as np
DATA=os.environ.get('KIRANA_DATA','/downloads/kirana10/Kirana10_Round1_Dataset')
IST='Asia/Kolkata'
def load_clean():
    o=pd.read_csv(f'{DATA}/orders.csv').drop_duplicates()
    o=o[~o.customer_id.str.startswith('QA')]; o=o[o.store_id!='S000']
    o['ts']=pd.to_datetime(o.order_ts_utc,utc=True); o['ist']=o.ts.dt.tz_convert(IST)
    o['month']=o.ist.dt.strftime('%Y-%m')
    o['paise']=(o.store_id.str.startswith('P'))&(o.ist.dt.tz_localize(None)>=pd.Timestamp('2026-09-15'))
    for c in ['gmv','discount','delivery_fee']: o.loc[o.paise,c]=o.loc[o.paise,c]/100
    return o
def delivered(o, r):
    d=o[o.status=='delivered'].copy()
    ref=r.groupby('order_id').amount_inr.sum(); d['refund']=d.order_id.map(ref).fillna(0)
    d['net']=d.gmv-d.discount+d.delivery_fee
    d['cm']=d.net-0.76*d.gmv-(32+1.5*d.delivered_minutes)-6-np.where(d.payment_method.isin(['UPI','card']),0.018*d.net,0)-d.refund
    d['late']=d.delivered_minutes>d.promised_minutes+5
    return d
def monthly(d, m):
    t=d.groupby('month').agg(orders=('order_id','size'),gmv=('gmv','sum'),net=('net','sum'),discount=('discount','sum'),
                             refund=('refund','sum'),cm=('cm','sum'),late_pct=('late','mean'),cm_po=('cm','mean'),
                             disc_po=('discount','mean'))
    t['late_pct']=(t.late_pct*100).round(2)
    t['spend']=m.groupby('month').spend_inr.sum()
    return t.round(2).reset_index()
if __name__=='__main__':
    o=load_clean(); r=pd.read_csv(f'{DATA}/refunds.csv'); m=pd.read_csv(f'{DATA}/marketing_spend.csv')
    m['month']=pd.to_datetime(m.date_ist).dt.strftime('%Y-%m')
    t=monthly(delivered(o,r),m); print(t.to_string())
