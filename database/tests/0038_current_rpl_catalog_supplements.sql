begin;
do $test$
declare
  result jsonb;
  primary_fact jsonb;
  actor text;
begin
  if (select count(*) from ff_private.ff_current_rpl_catalog_supplements)<>5
     or not exists(select 1 from pg_class where
       oid='ff_private.ff_current_rpl_catalog_supplements'::regclass
       and relrowsecurity and relforcerowsecurity)
  then raise exception 'Reviewed supplements missing or unprotected'; end if;
  foreach actor in array array['anon','authenticated','service_role'] loop
    if has_table_privilege(actor,'ff_private.ff_current_rpl_catalog_supplements',
        'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
      or has_any_column_privilege(actor,'ff_private.ff_current_rpl_catalog_supplements',
        'SELECT,INSERT,UPDATE,REFERENCES')
      or has_function_privilege(actor,
        'ff_private.ff_current_rpl_catalog_supplement_projection(jsonb,date)','EXECUTE')
    then raise exception 'Reviewed supplement privilege boundary exceeded'; end if;
  end loop;
  result:=ff_private.ff_current_rpl_catalog_supplement_projection('[]',date '2026-12-10');
  if jsonb_array_length(result)<>5
    or (select count(*) from jsonb_array_elements(result) v
      where v->'fact'->'home_goals'<>'null'::jsonb)<>1
    or result->0->'fact'->>'home'<>'cska'
    or result->0->'fact'->>'home_goals'<>'0'
    or result->0->'fact'->>'away_goals'<>'0'
    or result->0->>'reviewed_on'<>'2026-12-10'
    or result->0->>'source_a' not like 'https://%'
    or result->0->>'source_b' not like 'https://%'
  then raise exception 'Reviewed supplement content invalid'; end if;
  if ff_private.ff_current_rpl_catalog_supplement_projection('[]',date '2026-12-09')<>'[]'::jsonb
    or jsonb_array_length(ff_private.ff_current_rpl_catalog_supplement_projection('[]',date '2027-03-02'))<>4
    or jsonb_array_length(ff_private.ff_current_rpl_catalog_supplement_projection('[]',date '2027-04-20'))<>2
    or jsonb_array_length(ff_private.ff_current_rpl_catalog_supplement_projection('[]',date '2027-05-04'))<>1
    or ff_private.ff_current_rpl_catalog_supplement_projection('[]',date '2027-07-01')<>'[]'::jsonb
  then raise exception 'Reviewed supplement date cutoff invalid'; end if;
  -- The primary source wins, even with a changed round or different score.
  primary_fact:=jsonb_build_array(jsonb_build_object('round_number',4,'home','cska','away','rostov'));
  if jsonb_array_length(ff_private.ff_current_rpl_catalog_supplement_projection(
    primary_fact,date '2026-12-10'))<>4 then raise exception 'Duplicate directed pair accepted'; end if;
  -- A club already paired differently in the same round blocks the overlay.
  primary_fact:=jsonb_build_array(jsonb_build_object('round_number',24,'home','zenit','away','krasnodar'));
  if jsonb_array_length(ff_private.ff_current_rpl_catalog_supplement_projection(
    primary_fact,date '2026-12-10'))<>2 then raise exception 'Conflicting round/club accepted'; end if;
  if ff_private.ff_current_rpl_catalog_supplement_projection(null,date '2026-12-10')<>'[]'::jsonb
  then raise exception 'Missing primary snapshot accepted'; end if;
  begin
    update ff_private.ff_current_rpl_catalog_supplements set source_a='https://invalid.example'
      where round_number=3;
    raise exception 'Supplement mutation accepted' using errcode='XX000';
  exception when raise_exception then null;
  end;
  begin
    delete from ff_private.ff_current_rpl_catalog_supplements where round_number=3;
    raise exception 'Supplement deletion accepted' using errcode='XX000';
  exception when raise_exception then null;
  end;
  begin
    truncate ff_private.ff_current_rpl_catalog_supplements;
    raise exception 'Supplement truncate accepted' using errcode='XX000';
  exception when raise_exception then null;
  end;
end;
$test$;
rollback;
