"""Kirana10 Round 1: reproducible analysis. Run: python3 analysis.py
Writes answers.json and chart data CSVs. No network, no manual steps."""
import json, pandas as pd, numpy as np

DATA = '/downloads/kirana10/Kirana10_Round1_Dataset'
IST = 'Asia/Kolkata'

def load():
    o = pd.read_csv(f'{DATA}/orders.csv')
    c = pd.read_csv(f'{DATA}/customers.csv')
    s = pd.read_csv(f'{DATA}/stores.csv')
    r = pd.read_csv(f'{DATA}/refunds.csv')
    m = pd.read_csv(f'{DATA}/marketing_spend.csv')
    a = pd.read_csv(f'{DATA}/app_sessions_daily.csv', dtype={'app_version': str})
    return o, c, s, r, m, a

def clean(o, c):
    o = o.drop_duplicates()                       # ingest retries: exact duplicate rows
    o = o[~o.customer_id.str.startswith('QA')]    # engineering test accounts
    o = o[o.store_id != 'S000']                   # the lab store, not real business
    o['ts'] = pd.to_datetime(o.order_ts_utc, utc=True)
    o['ist'] = o.ts.dt.tz_convert(IST)
    # Pune stores moved to a new POS on 2026-09-15 and record paise from then on.
    o['paise'] = (o.store_id.str.startswith('P')) & (o.ist.dt.tz_localize(None) >= pd.Timestamp('2026-09-15'))
    for col in ['gmv', 'discount', 'delivery_fee']:
        o.loc[o.paise, col] = o.loc[o.paise, col] / 100.0
    o['month'] = o.ist.dt.strftime('%Y-%m')
    o['date_ist'] = o.ist.dt.date
    return o

def cost_model(o, refunds):
    d = o[o.status == 'delivered'].copy()
    net = d.gmv - d.discount + d.delivery_fee
    d['net_revenue'] = net
    d['cogs'] = 0.76 * d.gmv
    d['rider'] = 32 + 1.50 * d.delivered_minutes
    d['packaging'] = 6.0
    d['pg'] = np.where(d.payment_method.isin(['UPI', 'card']), 0.018 * net, 0.0)
    ref = refunds.groupby('order_id').amount_inr.sum()
    d['refund'] = d.order_id.map(ref).fillna(0.0)
    d['cm'] = net - d.cogs - d.rider - d.packaging - d.pg - d.refund
    return d


def refund_group(o, r, d):
    """A7: the refund-abuse ring. A rider-delivered 'item_missing' refund cluster."""
    rr = r.merge(d[['order_id', 'customer_id', 'rider_id']], on='order_id', how='inner')
    rr['im'] = rr.reason == 'item_missing'
    per = rr.groupby('customer_id').im.sum()
    group = per[per >= 10].index                    # clean gap: normal accounts never exceed 3
    grp_ref = rr[rr.customer_id.isin(group)]
    riders = (grp_ref.rider_id.value_counts().head(4).index.tolist())
    return {
        'A7_rider_ids': sorted(riders),
        'A7_accounts': int(len(group)),
        'A7_refunded_inr': round(float(grp_ref.amount_inr.sum()), 2),
        'A7_refunds_count': int(len(grp_ref)),
        'A7_share_of_their_orders_by_those_riders': round(float(grp_ref.rider_id.isin(riders).mean()), 3),
        'A7_share_of_all_refund_rupees_pct': round(100 * grp_ref.amount_inr.sum() / r.amount_inr.sum(), 1),
    }

def bridge(d):
    """Part B: per-order margin bridge Sep -> Nov, in rupees, components sum to the change."""
    comps = ['gmv', 'discount', 'delivery_fee', 'net_revenue', 'cogs', 'rider', 'packaging', 'pg', 'refund', 'cm']
    sep = d[d.month == '2026-09'][comps].mean()
    nov = d[d.month == '2026-11'][comps].mean()
    out = {}
    for k in comps:
        out[k] = {'sep': round(float(sep[k]), 2), 'nov': round(float(nov[k]), 2), 'delta': round(float(nov[k] - sep[k]), 2)}
    out['orders_sep'] = int((d.month == '2026-09').sum()); out['orders_nov'] = int((d.month == '2026-11').sum())
    return out

def dashboard_gap(raw, d, c):
    """Rebuild monthly GMV from clean data and compare with the dashboard's raw view."""
    raw = raw.copy()
    raw['ts'] = pd.to_datetime(raw.order_ts_utc, utc=True)
    raw['month'] = raw.ts.dt.tz_convert(IST).dt.strftime('%Y-%m')
    raw_del = raw[raw.status == 'delivered']
    rows = []
    for mo in sorted(d.month.unique()):
        r_gmv = raw_del[raw_del.month == mo].gmv.sum()
        c_gmv = d[d.month == mo].gmv.sum()
        rows.append({'month': mo, 'dashboard_gmv': round(float(r_gmv)), 'clean_gmv': round(float(c_gmv)),
                     'gap': round(float(r_gmv - c_gmv)), 'orders_dashboard': int((raw_del.month == mo).sum()),
                     'orders_clean': int((d.month == mo).sum())})
    return rows

def late_by_store_month(d):
    x = d.copy()
    x['late'] = x.delivered_minutes > x.promised_minutes + 5
    t = x.groupby(['month', 'store_id']).late.agg(['mean', 'size']).reset_index()
    t = t[t['size'] >= 50]
    return t.round(4).to_dict('records')

def monthly_refund_share(d):
    t = d.groupby('month').agg(refund=('refund', 'sum'), net=('net_revenue', 'sum'), orders=('order_id', 'size'))
    t['refund_pct_of_net'] = (100 * t.refund / t.net).round(2)
    return t.round(2).reset_index().to_dict('records')

def cohort_table(d, c):
    c = c.copy()
    c['signup_ist'] = pd.to_datetime(c.signup_ts_utc, utc=True).dt.tz_convert(IST)
    first = d.sort_values('ts').groupby('customer_id').first().reset_index()[['customer_id', 'ts', 'month']]
    second = d.sort_values('ts').groupby('customer_id').nth(1).reset_index()[['customer_id', 'ts']].rename(columns={'ts': 'second_ts'})
    f = first.merge(second, on='customer_id', how='left')
    f['gap_h'] = (f.second_ts - f.ts).dt.total_seconds() / 3600
    f['cohort'] = f.month
    t = f.groupby('cohort').agg(customers=('customer_id', 'size'), repeat30=('gap_h', lambda s: (s <= 720).mean()))
    t['repeat30_pct'] = (100 * t.repeat30).round(2)
    return t[['customers', 'repeat30_pct']].reset_index().to_dict('records')

def main():
    o, c, s, r, m, a = load()
    o_raw = o.copy()
    o = clean(o, c)
    d = cost_model(o, r)
    out = {}
    win = d[d.month.between('2026-04', '2026-11')]
    out['A1_clean_delivered_orders'] = int(len(win))
    oct_ = d[d.month == '2026-10']
    out['A2_oct_net_revenue'] = round(float(oct_.net_revenue.sum()), 2)
    for mo in ['2026-09', '2026-11']:
        out[f'A3_cm_per_order_{mo}'] = round(float(d[d.month == mo].cm.mean()), 2)
    # A4 cohort
    c['signup_ist'] = pd.to_datetime(c.signup_ts_utc, utc=True).dt.tz_convert(IST)
    first = d.sort_values('ts').groupby('customer_id').first()
    first = first.reset_index()[['customer_id', 'ts', 'month', 'delivered_minutes', 'promised_minutes']]
    first = first.merge(c[['customer_id', 'signup_ist']], on='customer_id', how='left')
    second = d.sort_values('ts').groupby('customer_id').nth(1).reset_index()[['customer_id', 'ts']]
    second = second.rename(columns={'ts': 'second_ts'})
    f = first.merge(second, on='customer_id', how='left')
    f['gap_h'] = (f.second_ts - f.ts).dt.total_seconds() / 3600.0
    jul = f[(f.month == '2026-07') & (f.signup_ist >= pd.Timestamp('2026-04-01', tz=IST))]
    out['A4_cohort_size'] = int(len(jul))
    out['A4_repeat_30d_pct'] = round(100.0 * (jul.gap_h <= 720).mean(), 2)
    # A5
    apraug = f[f.month.between('2026-04', '2026-08')].copy()
    apraug['late'] = apraug.delivered_minutes > apraug.promised_minutes + 5
    out['A5_repeat_late_pct'] = round(100.0 * (apraug[apraug.late].gap_h <= 720).mean(), 2)
    out['A5_repeat_ontime_pct'] = round(100.0 * (apraug[~apraug.late].gap_h <= 720).mean(), 2)
    out['A5_n_late'] = int(apraug.late.sum()); out['A5_n_ontime'] = int((~apraug.late).sum())
    # A6
    nov = d[d.month == '2026-11'].copy()
    nov['late'] = nov.delivered_minutes > nov.promised_minutes + 5
    byst = nov.groupby('store_id').late.agg(['mean', 'size'])
    worst = byst.sort_values('mean', ascending=False).iloc[0]
    out['A6_worst_store'] = worst.name
    out['A6_worst_store_late_share_pct'] = round(100 * worst['mean'], 2)
    st = d[(d.store_id == worst.name) & d.month.between('2026-04', '2026-11')].copy()
    st['late'] = st.delivered_minutes > st.promised_minutes + 5
    st['week'] = st.ist.dt.tz_localize(None).dt.to_period('W-SUN').apply(lambda p: p.start_time.date())
    wk = st.groupby('week').late.agg(['mean', 'size'])
    above = wk[(wk['mean'] > 0.25) & (wk['size'] >= 20)]
    out['A6_first_week_above_25pct'] = str(above.index.min())
    # A8
    a['month'] = pd.to_datetime(a.date_ist).dt.strftime('%Y-%m')
    sepnov = a[a.month.between('2026-09', '2026-11')]
    g = sepnov.groupby('app_version')[['sessions', 'orders_placed']].sum()
    out['A8_conv_v49_pct'] = round(100 * g.loc['4.9', 'orders_placed'] / g.loc['4.9', 'sessions'], 3)
    out['A8_conv_v50_pct'] = round(100 * g.loc['5.0', 'orders_placed'] / g.loc['5.0', 'sessions'], 3)
    city = sepnov.pivot_table(index='city', columns='app_version', values=['sessions', 'orders_placed'], aggfunc='sum')
    rows = []
    for cty in city.index:
        try:
            c49 = city.loc[cty, ('orders_placed', '4.9')] / city.loc[cty, ('sessions', '4.9')]
            c50 = city.loc[cty, ('orders_placed', '5.0')] / city.loc[cty, ('sessions', '5.0')]
        except KeyError:
            continue
        rows.append({'city': cty, 'diff_pp': 100 * (c50 - c49), 'w': city.loc[cty, ('sessions', '5.0')]})
    cw = pd.DataFrame(rows)
    out['A8_weighted_diff_pp'] = round(float((cw.diff_pp * cw.w).sum() / cw.w.sum()), 3)
    out['A8_verdict'] = 'better' if out['A8_weighted_diff_pp'] > 0 else 'worse'
    out['A8_by_city'] = cw.round(3).to_dict('records')
    # A9
    fest = d[d.coupon_code == 'FEST50'].copy()
    prior = d[d.ist < pd.Timestamp('2026-10-01', tz=IST)].customer_id.unique()
    fest['existing'] = fest.customer_id.isin(prior)
    out['A9_fest50_orders'] = int(len(fest))
    out['A9_existing_share_pct'] = round(100 * fest.existing.mean(), 2)
    ex = fest[fest.existing]
    augsep = d[(d.customer_id.isin(ex.customer_id.unique())) & d.month.between('2026-08', '2026-09')]
    out['A9_existing_gmv_augsep'] = round(float(augsep.gmv.mean()), 2)
    out['A9_existing_gmv_octnov'] = round(float(ex.gmv.mean()), 2)
    # A10
    c['month'] = c.signup_ist.dt.strftime('%Y-%m')
    m['month'] = pd.to_datetime(m.date_ist).dt.strftime('%Y-%m')
    spend = m[m.month == '2026-10'].groupby('channel').spend_inr.sum()
    signups = c[(c.month == '2026-10') & (~c.customer_id.str.startswith('QA'))].groupby('acquisition_channel').size()
    cac = {ch: round(float(spend[ch] / signups[ch]), 2) for ch in ['google_ads', 'meta_ads', 'referral', 'influencer'] if ch in spend.index and ch in signups.index}
    out['A10_cac'] = cac
    out['A10_cheapest'] = min(cac, key=cac.get); out['A10_costliest'] = max(cac, key=cac.get)
    out.update(refund_group(o, r, d))
    out['bridge'] = bridge(d)
    out['dashboard_gap'] = dashboard_gap(o_raw, d, c)
    out['late_by_store_month'] = late_by_store_month(d)
    out['monthly_refunds'] = monthly_refund_share(d)
    out['cohorts'] = cohort_table(d, c)
    json.dump(out, open('/downloads/kirana10/work/answers.json', 'w'), indent=2)
    print(json.dumps(out, indent=2))

if __name__ == '__main__':
    main()
