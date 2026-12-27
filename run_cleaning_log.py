import duckdb, json
con = duckdb.connect()
con.execute(open('sql/01_clean.sql').read())
q = lambda s: con.execute(s).fetchone()[0]
log = {}
log['raw_rows'] = q("select count(*) from raw")
log['city_variants'] = con.execute("select city, count(*) n from raw group by 1 order by 2 desc").fetchall()
log['city_null_after_map'] = q("select count(*) from s2 where city_clean is null")
log['city_rows_fixed'] = q("select count(*) from s2 where trim(city)<>city_clean or city<>trim(city)")
log['utc_rows'] = q("select count(*) from s1 where was_utc")
log['utc_rows_hour_changes_bucket'] = q("select count(*) from s1 where (hour(CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP))<4) <> (hour(ts_ist)<4) and was_utc")
log['dup_rows_removed'] = q("select count(*) from s2") - q("select count(*) from s3")
log['rows_after_dedup'] = q("select count(*) from s3")
log['test_rows_raw'] = q("select count(*) from s2 where is_test")
log['test_rows_removed_after_dedup'] = q("select count(*) from s3 where is_test")
log['dup_pairs_all_app_plus_legacy'] = q("select count(*) from (select order_id from s2 group by 1 having count(*)=2 and count(distinct source_system)=2)")
log['dup_pairs_ts_mismatch_after_tz_fix'] = q("select count(*) from (select order_id from s2 group by 1 having count(*)>1 and count(distinct ts_ist)>1)")
log['rows_after_test_removal'] = q("select count(*) from s4")
for s in ['CANCELLED','REFUNDED','DELIVERED']:
    log['status_'+s] = q(f"select count(*) from s4 where status='{s}'")
log['refund_rows_link_ok'] = q("select count(*) from refunds r join orders o using(order_id)")
log['delivered_clean'] = q("select count(*) from orders")
print(json.dumps(log, indent=1, default=str))
