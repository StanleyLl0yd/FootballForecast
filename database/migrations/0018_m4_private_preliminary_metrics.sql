-- Authorized private preliminary aggregates only; independent of 0017.
-- No played-final, settlement, model or publication authority.
create table ff_private.ff_m4_preliminary_metrics (
  github_run_id bigint not null check (github_run_id > 0),
  github_run_attempt integer not null check (github_run_attempt > 0),
  code_sha text not null check (code_sha ~ '^[0-9a-f]{40}$'),
  cohort text not null default 'RPL_2026_27_R15' check (cohort='RPL_2026_27_R15'),
  model_sha256 text not null default
    'b3eeb4cf950c38507572c6c6b4e3db7f133cf7cc2ee0593b2d940c66394b0a0c'
    check (model_sha256='b3eeb4cf950c38507572c6c6b4e3db7f133cf7cc2ee0593b2d940c66394b0a0c'),
  classification text not null default 'PRIVATE_PRELIMINARY_PROVIDER_AGREEMENT_UNVERIFIED'
    check (classification='PRIVATE_PRELIMINARY_PROVIDER_AGREEMENT_UNVERIFIED'),
  tracked_fixtures integer not null default 8 check (tracked_fixtures=8),
  forecasts integer not null default 6 check (forecasts=6),
  abstentions integer not null default 2 check (abstentions=2),
  preliminary_scored integer not null check (preliminary_scored between 1 and 4),
  excluded_forecasts integer not null check (excluded_forecasts=6-preliminary_scored),
  mean_log_loss double precision not null check (mean_log_loss between 0 and 35),
  mean_brier double precision not null check (mean_brier between 0 and 2.000000001),
  mean_rps double precision not null check (mean_rps between 0 and 2.000000001),
  prior_log_loss double precision not null check (abs(prior_log_loss-ln(3.0)) < 1e-9),
  prior_brier double precision not null check (abs(prior_brier-2.0/3.0) < 1e-9),
  prior_rps double precision not null check (prior_rps between 0.222222221 and 0.555555557),
  played_final_attested boolean not null default false check (not played_final_attested),
  kdk_clearance_attested boolean not null default false check (not kdk_clearance_attested),
  settlement_authorized boolean not null default false check (not settlement_authorized),
  model_approved boolean not null default false check (not model_approved),
  publication_authorized boolean not null default false check (not publication_authorized),
  holdout_2025_26_read boolean not null default false check (not holdout_2025_26_read),
  recorded_at timestamptz not null default clock_timestamp(),
  primary key (github_run_id, github_run_attempt)
);

create function ff_private.ff_m4_preliminary_metrics_clock()
returns trigger language plpgsql set search_path = '' as $m4$
begin
  new.recorded_at := pg_catalog.clock_timestamp();
  return new;
end;
$m4$;
revoke all on function ff_private.ff_m4_preliminary_metrics_clock()
  from public,anon,authenticated,service_role;
create trigger ff_m4_preliminary_server_clock before insert
  on ff_private.ff_m4_preliminary_metrics for each row
  execute function ff_private.ff_m4_preliminary_metrics_clock();
create trigger ff_m4_preliminary_immutable before update or delete
  on ff_private.ff_m4_preliminary_metrics for each row
  execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_preliminary_no_truncate before truncate
  on ff_private.ff_m4_preliminary_metrics for each statement
  execute function ff_private.ff_reject_ingest_mutation();
alter table ff_private.ff_m4_preliminary_metrics enable row level security;
alter table ff_private.ff_m4_preliminary_metrics force row level security;
revoke all on ff_private.ff_m4_preliminary_metrics
  from public,anon,authenticated,service_role;
comment on table ff_private.ff_m4_preliminary_metrics is
  'Private preliminary aggregates only; not final played evidence or settlement.';
