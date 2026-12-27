"""Check Part A against the assignment; exits nonzero if any assertion fails."""
import json
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parent
failures=[]
checks=0

def check(label, actual, expected):
    global checks
    checks+=1
    good=actual==expected
    print(('PASS' if good else 'FAIL')+' | '+label+f' | actual={actual!r} expected={expected!r}')
    if not good: failures.append(label)

def readcsv(path):
    return pd.read_csv(ROOT/path,keep_default_na=False)

def readjson(path):
    return json.loads((ROOT/path).read_text(encoding='utf-8'))

required=['outputs/ingest_report.json','outputs/audit_report.csv','outputs/validation_report.csv','outputs/clean_log.json','outputs/rejected_rows.csv','outputs/imputation_experiment.csv','data/clean/subscribers.csv','data/clean/tickets.csv','data/clean/monthly_usage.csv']
for name in required:
    check('exists '+name,(ROOT/name).is_file(),True)
if all((ROOT/name).is_file() for name in required):
    ingest=readjson('outputs/ingest_report.json')
    for k,v in {'raw_rows_fetched':3594,'unique_tickets':3582,'duplicates_removed':12,'api_calls':83,'pages_with_data':72,'rate_limited_429':9,'timeouts':1,'simulated_wait_seconds':19,'auth_failure_status':401,'auth_failure_retried':False}.items():
        check('ingest.'+k,ingest.get(k),v)
    audit=dict(zip(readcsv('outputs/audit_report.csv')['check'],readcsv('outputs/audit_report.csv')['value']))
    for k,v in {'rows':2450,'exact_duplicate_rows':30,'key_duplicate_rows_after_exact':20,'missing_tenure_months':90,'missing_monthly_charges_inr':60,'missing_support_calls_30d':25,'missing_plan_id':5,'contract_distinct_raw':13,'city_distinct_raw':32,'tenure_out_of_range':6,'monthly_charges_not_positive':8,'billing_total_mismatch':90,'unparseable_signup_date':18,'unknown_plan_id':7}.items():
        check('audit.'+k,audit.get(k),v)
    val=readcsv('outputs/validation_report.csv')
    expected_raw={('contract','allowed'):1136,('monthly_charges_inr','min'):8,('monthly_charges_inr','required'):60,('plan_id','allowed'):7,('plan_id','required'):5,('support_calls_30d','required'):25,('tenure_months','max'):3,('tenure_months','min'):3,('tenure_months','required'):90}
    got={(r.field,r.rule):int(r.violations) for r in val[val.stage=='raw'].itertuples() if r.field!='ALL'}
    check('validation raw field-rule counts',got,expected_raw)
    for stage,n in [('raw',1255),('clean',0)]:
        x=val[(val.stage==stage)&(val.field=='ALL')&(val.rule=='rows_with_any_violation')]
        check('validation '+stage+' rows with violations',int(x.iloc[0].violations) if len(x)==1 else None,n)
    check('validation clean field violations',len(val[(val.stage=='clean')&(val.field!='ALL')]),0)
    log=readjson('outputs/clean_log.json')
    for k,v in {'exact_duplicates_dropped':30,'stale_key_duplicates_dropped':20,'rejected_subscribers':12,'imputed_tenure_months':96,'imputed_monthly_charges_inr':68,'imputed_support_calls_30d':25,'billing_mismatch_flagged':70,'signup_date_invalid_flagged':18,'subscribers_out':2388,'tickets_out':3568,'usage_rows_out':14328,'rejected_tickets':14,'rejected_usage_rows':72}.items():
        check('clean_log.'+k,log.get(k),v)
    check('identical SHA256',log.get('sha256_run1'),log.get('sha256_run2'))
    subs=readcsv('data/clean/subscribers.csv')
    tickets=readcsv('data/clean/tickets.csv')
    usage=readcsv('data/clean/monthly_usage.csv')
    cols=['subscriber_id','name','phone','city','plan_id','contract','tenure_months','monthly_charges_inr','support_calls_30d','autopay','signup_date','cancellation_reason','retention_offer_declined','churned','tenure_months_imputed','monthly_charges_inr_imputed','support_calls_30d_imputed','billing_mismatch','signup_date_invalid']
    check('subscriber column order',list(subs.columns),cols)
    check('subscriber rows',len(subs),2388)
    check('subscriber unique IDs',subs.subscriber_id.nunique(),2388)
    check('subscriber unique phones',subs.phone.astype(str).nunique(),2388)
    check('subscriber phone length 10',bool(subs.phone.astype(str).str.fullmatch(r'\d{10}').all()),True)
    check('subscriber churn count',int(subs.churned.sum()),331)
    check('subscriber autopay Yes',int((subs.autopay=='Yes').sum()),1059)
    check('subscriber cities',subs.city.nunique(),8)
    check('subscriber contracts',set(subs.contract),{'month-to-month','one-year','two-year'})
    for col in ['tenure_months','support_calls_30d','retention_offer_declined','churned']:
        check(col+' integer representation',bool(subs[col].astype(str).str.fullmatch(r'-?\d+').all()),True)
    check('tickets rows',len(tickets),3568)
    check('tickets unresolved',int((tickets.resolution_hours.astype(str)=='').sum()),76)
    check('usage rows',len(usage),14328)
    rej=readcsv('outputs/rejected_rows.csv')
    check('rejected rows',len(rej),98)
    for entity,n in [('subscriber',12),('ticket',14),('monthly_usage',72)]:
        check('rejected '+entity,int((rej.entity==entity).sum()),n)
    exp=readcsv('outputs/imputation_experiment.csv').set_index('strategy')
    for strategy in ['global_mean','global_median','plan_median']:
        check('imputation strategy exists '+strategy,strategy in exp.index,True)
    if set(['global_mean','global_median','plan_median']).issubset(exp.index):
        for strategy,ok in [('global_mean',float(exp.loc['global_mean','mae_inr'])>=150),('global_median',float(exp.loc['global_median','mae_inr'])>=150),('plan_median',float(exp.loc['plan_median','mae_inr'])<=80)]:
            check('MAE band '+strategy,ok,True)
print(f'\n{checks-len(failures)}/{checks} checks passed')
if failures:
    print('Failed checks:',', '.join(failures))
    raise SystemExit(1)
