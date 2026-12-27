"""Part A subscriber audit, deterministic cleaning, and imputation experiment."""
import hashlib
import json
import os
import random
from collections import Counter
import pandas as pd
from part_a_ingest import main as ingest
from schema_check import SCHEMA, validate_record

COLS = ['subscriber_id','name','phone','city','plan_id','contract','tenure_months','monthly_charges_inr','support_calls_30d','autopay','signup_date','cancellation_reason','retention_offer_declined','churned','tenure_months_imputed','monthly_charges_inr_imputed','support_calls_30d_imputed','billing_mismatch','signup_date_invalid']
NUMS = ['tenure_months','monthly_charges_inr','support_calls_30d']

def read(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)

def missing(series):
    return series.astype(str).str.strip().str.lower().isin(['','na','null','none'])

def audit(raw, plans):
    t = pd.to_numeric(raw.tenure_months, errors='coerce')
    c = pd.to_numeric(raw.monthly_charges_inr, errors='coerce')
    b = pd.to_numeric(raw.total_billed_inr, errors='coerce')
    valid = t.between(1,72) & c.gt(0)
    vals = [len(raw),int(raw.duplicated().sum()),int(raw.drop_duplicates().duplicated('subscriber_id').sum()),
            int(missing(raw.tenure_months).sum()),int(missing(raw.monthly_charges_inr).sum()),
            int(missing(raw.support_calls_30d).sum()),int(missing(raw.plan_id).sum()),
            raw.contract.nunique(),raw.city.nunique(),int((t.notna() & ~t.between(1,72)).sum()),
            int(c.le(0).sum()),int((valid & b.ne(t*c)).sum()),
            int(pd.to_datetime(raw.signup_date,errors='coerce',format='mixed').isna().sum()),
            int((~missing(raw.plan_id) & ~raw.plan_id.isin(plans)).sum())]
    checks = ['rows','exact_duplicate_rows','key_duplicate_rows_after_exact','missing_tenure_months','missing_monthly_charges_inr','missing_support_calls_30d','missing_plan_id','contract_distinct_raw','city_distinct_raw','tenure_out_of_range','monthly_charges_not_positive','billing_total_mismatch','unparseable_signup_date','unknown_plan_id']
    pd.DataFrame({'check':checks,'value':vals}).to_csv('outputs/audit_report.csv',index=False)

def validation(raw,clean):
    result=[]
    for stage,df in [('raw',raw),('clean',clean)]:
        counts=Counter(); any_bad=0
        for record in df.to_dict('records'):
            problems=validate_record(record,SCHEMA)
            any_bad+=bool(problems)
            counts.update(problems)
        for (field,rule),n in sorted(counts.items()):
            result.append([stage,field,rule,n])
        result.append([stage,'ALL','rows_with_any_violation',any_bad])
    pd.DataFrame(result,columns=['stage','field','rule','violations']).to_csv('outputs/validation_report.csv',index=False)

def clean_subscribers(raw,plans):
    d=raw.copy(deep=True)
    for col in d:
        d[col]=d[col].astype(str).map(lambda x:' '.join(x.split()))
        if col!='cancellation_reason':
            d.loc[missing(d[col]),col]=''
    d['name']=d.name.str.title()
    d['phone']=d.phone.str.replace(r'\D','',regex=True).str[-10:]
    d['city']=d.city.str.title()
    d['contract']=d.contract.str.lower().str.replace(' ','-',regex=False).str.replace('mnth-to-month','month-to-month',regex=False)
    before=len(d)
    d=d.drop_duplicates(keep='first')
    exact=before-len(d)
    before=len(d)
    d=d.sort_values('last_updated',kind='stable').drop_duplicates('subscriber_id',keep='last')
    stale=before-len(d)
    bad=d[~d.plan_id.isin(plans)].copy()
    rejected=[['subscriber',r.subscriber_id,'missing_plan_id' if not r.plan_id else 'unknown_plan_id'] for r in bad.itertuples()]
    d=d[d.plan_id.isin(plans)].copy()
    for col in NUMS:
        d[col]=pd.to_numeric(d[col],errors='coerce')
    d.loc[~d.tenure_months.between(1,72),'tenure_months']=float('nan')
    d.loc[d.monthly_charges_inr.le(0),'monthly_charges_inr']=float('nan')
    for col in NUMS:
        flag=col+'_imputed'
        d[flag]=d[col].isna()
        if col=='monthly_charges_inr':
            d[col]=d[col].fillna(d.groupby('plan_id')[col].transform('median'))
        else:
            d[col]=d[col].fillna(d[col].median())
    dates=pd.to_datetime(d.signup_date,errors='coerce',format='mixed')
    d['signup_date_invalid']=dates.isna()
    d['signup_date']=dates.dt.strftime('%Y-%m-%d').fillna('')
    billed=pd.to_numeric(d.total_billed_inr,errors='coerce')
    d['billing_mismatch']=(~d.tenure_months_imputed & ~d.monthly_charges_inr_imputed & billed.ne(d.tenure_months*d.monthly_charges_inr))
    for col in ['tenure_months','support_calls_30d','retention_offer_declined','churned']:
        d[col]=pd.to_numeric(d[col]).astype(int)
    d=d.sort_values('subscriber_id').reset_index(drop=True)
    return d[COLS],rejected,exact,stale

def experiment(clean):
    d=clean.loc[~clean.monthly_charges_inr_imputed].sort_values('subscriber_id').reset_index(drop=True)
    selected=random.Random(7).sample(range(len(d)),200)
    hold=d.iloc[selected]; remaining=d.drop(index=selected)
    truth=hold.monthly_charges_inr.astype(float)
    methods={'global_mean':pd.Series(remaining.monthly_charges_inr.mean(),index=hold.index),
             'global_median':pd.Series(remaining.monthly_charges_inr.median(),index=hold.index),
             'plan_median':hold.plan_id.map(remaining.groupby('plan_id').monthly_charges_inr.median())}
    pd.DataFrame([[k,(truth-v).abs().mean()] for k,v in methods.items()],columns=['strategy','mae_inr']).to_csv('outputs/imputation_experiment.csv',index=False)

def one_run(raw,plans,tickets,usage):
    clean,rejected,exact,stale=clean_subscribers(raw,plans)
    os.makedirs('data/clean',exist_ok=True)
    clean.to_csv('data/clean/subscribers.csv',index=False)
    valid=set(clean.subscriber_id)
    tk=pd.DataFrame(tickets).sort_values('ticket_id').copy()
    orphan=tk[~tk.subscriber_id.isin(valid)]
    rejected += [['ticket',x,'orphan_subscriber'] for x in orphan.ticket_id]
    tk=tk[tk.subscriber_id.isin(valid)].copy()
    tk['created_at']=pd.to_datetime(tk.created_at).dt.strftime('%Y-%m-%dT%H:%M:%S')
    tk.to_csv('data/clean/tickets.csv',index=False)
    orphan_usage=usage[~usage.subscriber_id.isin(valid)]
    rejected += [['monthly_usage',f'{r.subscriber_id}|{r.month}','orphan_subscriber'] for r in orphan_usage.itertuples()]
    good_usage=usage[usage.subscriber_id.isin(valid)]
    good_usage.to_csv('data/clean/monthly_usage.csv',index=False)
    pd.DataFrame(rejected,columns=['entity','record_id','reason']).to_csv('outputs/rejected_rows.csv',index=False)
    report=dict(exact_duplicates_dropped=exact,stale_key_duplicates_dropped=stale,rejected_subscribers=sum(r[0]=='subscriber' for r in rejected),
                imputed_tenure_months=int(clean.tenure_months_imputed.sum()),imputed_monthly_charges_inr=int(clean.monthly_charges_inr_imputed.sum()),
                imputed_support_calls_30d=int(clean.support_calls_30d_imputed.sum()),billing_mismatch_flagged=int(clean.billing_mismatch.sum()),
                signup_date_invalid_flagged=int(clean.signup_date_invalid.sum()),subscribers_out=len(clean),tickets_out=len(tk),
                usage_rows_out=len(good_usage),rejected_tickets=len(orphan),rejected_usage_rows=len(orphan_usage))
    sha=hashlib.sha256(open('data/clean/subscribers.csv','rb').read()).hexdigest()
    return clean,report,sha

def main():
    os.makedirs('outputs',exist_ok=True)
    raw=read('data/raw_subscribers.csv')
    plans=set(read('data/plans.csv').plan_id)
    usage=read('data/monthly_usage.csv')
    tickets=ingest()
    audit(raw,plans)
    clean,report,sha1=one_run(raw,plans,tickets,usage)
    validation(raw,clean)
    experiment(clean)
    _,_,sha2=one_run(raw,plans,tickets,usage)
    report.update(sha256_run1=sha1,sha256_run2=sha2)
    with open('outputs/clean_log.json','w') as f:
        json.dump(report,f,indent=2)
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    main()
