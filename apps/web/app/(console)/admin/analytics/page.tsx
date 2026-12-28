import 'server-only';
import {PageHeading} from '@/components/empty-state';
import {readOwnerAnalytics} from '@/lib/owner-analytics';
import {CurrentFormAccuracy} from '@/components/current-form-accuracy';
import {ColdStartAccuracy} from '@/components/cold-start-accuracy';
import {CalendarContextCoveragePanel} from '@/components/calendar-context-coverage';
import {
  CLUBS,catalogEntries,catalogFactLabel,catalogForecastStatus,catalogScheduleLabel,clubName,decimal,displayDay,displayTime,isUpcomingWindow,lifecycleLabel,matchUpdateEvidence,parseCatalogRound,parseOwnerScope,percent,reasonLabel,roundRefreshLabel,
  summarizeCatalogTeam,summarizeTeamForecasts,type CatalogForecastStatus,type CurrentCatalog,type MatchUpdateEvidence,type Scope,type TeamForecastSummary,type Metrics,type StrictForecast,type WindowForecast,type Snapshot,
} from '@/lib/owner-analytics-contract';

export const dynamic='force-dynamic';
export const revalidate=0;
export const runtime='nodejs';

type Forecast=WindowForecast|StrictForecast;
const isWindow=(f:Forecast):f is WindowForecast=>'window_start' in f;
const fixtureLabel=(f:Forecast)=>clubName(f.home_club_key)+' — '+clubName(f.away_club_key);

function MatchUpdatePanel({evidence,f}:{evidence:MatchUpdateEvidence|null;f:WindowForecast}){
  if(evidence===null)return <p>История обновлений неполна. Уточните фильтр.</p>;
  const {refresh,form}=evidence;
  const missing=(state:'NOT_RECORDED'|'UNAVAILABLE'|'INCOMPLETE')=>
    state==='UNAVAILABLE'?'Журнал недоступен.':state==='INCOMPLETE'?
      'История неполна. Уточните фильтр.':'Нет сохранённой записи.';
  const delta=(value:number,original:number|null)=>{
    if(original===null)return '—';
    const pp=Math.round((value-original)*1000)/10;
    return (pp>0?'+':'')+pp.toLocaleString('ru-RU',{maximumFractionDigits:1})+' п.п.';
  };
  return <div className="owner-match-result">
    <h4>Последняя регулярная проверка</h4>
    {refresh.state==='RECORDED'?<>
      <p>{displayTime(refresh.row.checked_at)} · {roundRefreshLabel(refresh.row.status)}.</p>
      <small>Наблюдение источника: {displayTime(refresh.row.observed_at)}.</small>
    </>:<p>{missing(refresh.state)}</p>}
    {form.state!=='NOT_APPLICABLE'&&<>
      <h4>Последняя сохранённая динамическая версия</h4>
      {form.state==='RECORDED'?<>
        <p>Версия {form.row.revision} · {displayTime(form.row.committed_at)}.
          {' '}Отдельный эксперимент с текущей формой; не заменяет первоначальный прогноз.</p>
        <div className="owner-probabilities">
          <div><small>П1</small><strong>{percent(form.row.home_win)}</strong><small>{delta(form.row.home_win,f.home_win)}</small></div>
          <div><small>Ничья</small><strong>{percent(form.row.draw)}</strong><small>{delta(form.row.draw,f.draw)}</small></div>
          <div><small>П2</small><strong>{percent(form.row.away_win)}</strong><small>{delta(form.row.away_win,f.away_win)}</small></div>
        </div>
        <p>Ожидаемые голы: {decimal(form.row.expected_home,2)} : {decimal(form.row.expected_away,2)}.</p>
        <small>Изменения относительно первоначальной версии; срез данных {displayTime(form.row.source_cut_at)}.
          {' '}Это не подтверждение улучшения точности.</small>
      </>:<p>{missing(form.state)}</p>}
    </>}
  </div>;
}

function MatchCard({f,evidence}:{f:Forecast;evidence?:MatchUpdateEvidence|null}) {
  const window=isWindow(f);
  const planned=window
    ? f.agreed_scheduled_kickoff_at?'Согласованное плановое время: '+displayTime(f.agreed_scheduled_kickoff_at):
      f.agreed_scheduled_local_day?'Согласованная дата: '+displayDay(f.agreed_scheduled_local_day)+' · время неизвестно':
      displayDay(f.window_start)+' – '+displayDay(f.window_end)+' · время неизвестно'
    :displayTime(f.kickoff_at);
  const committed=window?f.committed_at:f.forecast_committed_at;
  return <article className="panel owner-match" id={window&&f.revision===1?`window-${f.fixture_key}`:undefined}>
    <div className="forecast-record-head">
      <div><small>Тур {f.round_number} · версия {f.revision}{f.zenit_match?' · Зенит':''}</small>
        <h3>{fixtureLabel(f)}</h3></div>
      <span>{window?lifecycleLabel(f.lifecycle_status):'Архив A5 · запланированное время'}</span>
    </div>
    <p className="forecast-provenance">{planned}</p>
    {f.entry_kind==='ABSTAIN'?<p>Прогноз не сформирован: {reasonLabel(f.abstention_reason)}.</p>:<>
      <div className="owner-probabilities">
        <div><small>П1</small><strong>{percent(f.home_win)}</strong></div>
        <div><small>Ничья</small><strong>{percent(f.draw)}</strong></div>
        <div><small>П2</small><strong>{percent(f.away_win)}</strong></div>
      </div>
      <div className="owner-probability-bar" aria-hidden="true">
        <span style={{width:100*(f.home_win??0)+'%'}}/>
        <span style={{width:100*(f.draw??0)+'%'}}/>
        <span style={{width:100*(f.away_win??0)+'%'}}/>
      </div>
      <p>Ожидаемые голы модели: <strong>{decimal(f.expected_home,2)} : {decimal(f.expected_away,2)}</strong>
        <small> · Не наблюдаемый xG</small></p>
      <div className="owner-market-grid">
        <div><small>ТБ 2,5</small><strong>{percent(f.derived_over_2_5)}</strong></div>
        <div><small>ТМ 2,5</small><strong>{percent(f.derived_under_2_5)}</strong></div>
        <div><small>Обе забьют</small><strong>{percent(f.derived_both_teams_score)}</strong></div>
      </div>
      <p>Вероятные счета: {f.derived_top_scorelines?.map(s=>
        <span className="owner-score" key={s.home+':'+s.away}>{s.home}:{s.away} · {percent(s.probability)}</span>)}
      </p>
      <small>Счета 0–8 по каждой команде, остаток за пределами сетки: {percent(f.derived_score_grid_tail)}.</small>
    </>}
    {window&&<div className="owner-match-result">
      {f.latest_result_state==='AGREED'?<p>Предварительный счёт: <strong>{f.agreed_home_goals}:{f.agreed_away_goals}</strong>
        {' · '}{f.eligible_original_for_preliminary_evaluation?'учтён в предварительной оценке':'не допущен к оценке'}</p>:
        f.latest_result_state?<p>{lifecycleLabel(f.latest_result_state)}: {reasonLabel(f.latest_result_reason)}</p>:
        <p>Согласованного результата пока нет.</p>}
      <small>Наблюдения: расписание {f.latest_schedule_revision??'—'}, результат {f.latest_result_revision??'—'}.
        Фактическое начало и финальное решение не удостоверены.</small>
    </div>}
    <p className="forecast-provenance">Предматчевая версия {f.revision}; запись: {displayTime(committed)}.
      {' '}Фиксированная модель Пуассона.</p>
    {window&&f.revision===1&&evidence!==undefined&&<MatchUpdatePanel evidence={evidence} f={f}/>}
  </article>;
}
function CatalogForecastCell({status,schedule}:{status:CatalogForecastStatus;schedule:string|null}) {
  if(status.state==='OUTSIDE_SCOPE')return <>Вне выборки прогнозов</>;
  if(status.state==='NOT_CAPTURED')return <>Нет записи в выборке</>;
  if(status.state==='UNAVAILABLE')return <>Недостаточно однозначной истории</>;
  if(status.state==='ROUND_MISMATCH')return <>Тур записи отличается; см. историю</>;
  if(!('original' in status))return null;
  const f=status.original;
  return <><a href={`#window-${f.fixture_key}`}>{f.entry_kind==='FORECAST'?'Первоначальный прогноз':'Воздержание'}</a>
    {f.entry_kind==='FORECAST'?<small>П1 {percent(f.home_win)} · Н {percent(f.draw)} · П2 {percent(f.away_win)}</small>:
      <small>{reasonLabel(f.abstention_reason)}</small>}
    {schedule&&<small>{schedule}</small>}</>;
}
function CurrentCatalogPanel({catalog,readAt,scope,catalogRound,forecasts}:{
  catalog:CurrentCatalog|null|undefined;readAt:string;scope:Scope;catalogRound:number;
  forecasts:readonly WindowForecast[];
}) {
  if(!catalog)return <section className="panel informative">
    <h2>Актуальный календарь и результаты РПЛ</h2>
    <p>Согласованный приватный каталог пока не доступен через этот интерфейс.</p>
  </section>;
  const team=scope.team||'zenit';
  const summary=summarizeCatalogTeam(catalog,team);
  const entries=catalogEntries(catalog);
  const supplemented=catalog.supplements?.length??0;
  const selected=entries.filter(({fact:f})=>(catalogRound===0||f.round_number===catalogRound)
    &&(!scope.team||f.home===scope.team||f.away===scope.team))
    .sort(({fact:a},{fact:b})=>a.round_number-b.round_number||a.home.localeCompare(b.home)||a.away.localeCompare(b.away));
  const outcomes={W:'В',D:'Н',L:'П'} as Record<string,string>;
  return <section className="panel informative">
    <h2>Актуальный календарь и результаты РПЛ</h2>
    <p>Последнее согласованное наблюдение: <strong>{displayTime(catalog.observed_at)}</strong>.
      {' '}Источники: RSSSF и MatchTV. Подтверждено {catalog.facts.length}/240 · {percent(catalog.facts.length/240)}.</p>
    <div className="owner-market-grid">
      <div><small>Согласованные результаты</small><strong>{catalog.agreed_finished}</strong></div>
      <div><small>Календарные окна на момент сбора</small><strong>{catalog.agreed_scheduled}</strong></div>
      <div><small>Нет записи в основном наблюдении</small><strong>{catalog.excluded}</strong></div>
    </div>
    {catalog.supplements!==undefined&&<p>Дополнительно подтверждено: <strong>{supplemented}</strong>.
      {' '}Общее покрытие: <strong>{entries.length}/240 · {percent(entries.length/240)}</strong>.
      {' '}Без подтверждения: {catalog.excluded-supplemented}. Дополнения не меняют дату
      основного наблюдения и показываются отдельно с датой проверки и ссылками.</p>}
    <h3>{clubName(team)} · Фактическая форма</h3>
    <p>Подтверждено {summary.tracked}/30 матчей: {summary.played} со счётом,
      {' '}{summary.scheduled} без счёта, {summary.missing} отсутствуют.</p>
    {summary.played>0?<><div className="owner-market-grid">
      <div><small>В / Н / П</small><strong>{summary.wins} / {summary.draws} / {summary.losses}</strong></div>
      <div><small>Очки по подтверждённым счетам</small><strong>{summary.points}</strong></div>
      <div><small>Голы за / против</small><strong>{summary.goalsFor} / {summary.goalsAgainst}</strong></div>
    </div>
    <h4>Последние {summary.recent.length} подтверждённых результатов</h4>
    <div className="owner-table-scroll"><table className="owner-table">
      <thead><tr><th>Дата</th><th>Соперник</th><th>Поле</th><th>Счёт команды</th><th>Исход</th><th>Источник</th></tr></thead>
      <tbody>{summary.recent.map(f=><tr key={f.round}>
        <td>{displayDay(f.day)}</td><td>{clubName(f.opponent)}</td>
        <td>{f.home?'Дома':'В гостях'}</td><td>{f.scored}:{f.conceded}</td>
        <td>{outcomes[f.outcome]}</td><td>{f.evidence?'Доп. подтверждение':'RSSSF / MatchTV'}</td></tr>)}</tbody>
    </table></div></>:<p>Нет подтверждённых результатов команды.</p>}
    <details open={catalogRound!==0}>
      <summary>Календарь и результаты в выбранном фильтре · {selected.length}</summary>
      {!selected.length?<p>Нет подтверждённых записей.</p>:<div className="owner-table-scroll">
        <table className="owner-table"><thead><tr><th>Тур</th><th>Дата / окно каталога</th><th>Матч</th>
          <th>Счёт</th><th>Статус факта</th><th>Прогноз по окну</th></tr></thead>
          <tbody>{selected.map(({fact:f,evidence})=>{
            const status=catalogForecastStatus(f,forecasts,scope);
            return <tr key={f.home+':'+f.away}>
            <td>{f.round_number}</td><td>{displayDay(f.window_start)}
              {f.window_start!==f.window_end?' — '+displayDay(f.window_end):''}</td>
            <td>{clubName(f.home)} — {clubName(f.away)}</td>
            <td>{f.home_goals===null?'—':f.home_goals+':'+f.away_goals}</td>
            <td>{evidence?<>{f.home_goals===null?'Доп. календарное окно · время в каталоге не указано':'Доп. подтверждённый результат'}
              {' · '}{displayDay(evidence.reviewed_on)}{' · '}
              <a href={evidence.source_a}>Источник 1</a>{' / '}<a href={evidence.source_b}>Источник 2</a>
              </>:catalogFactLabel(f,readAt)}</td>
            <td><CatalogForecastCell status={status} schedule={catalogScheduleLabel(f,status,readAt)}/></td>
          </tr>})}</tbody></table>
      </div>}
    </details>
    <p className="source-lab-note">Форма рассчитана по доступным подтверждённым счетам всего сезона,
      не по официальной турнирной таблице. Пропущенные матчи не считаются поражениями или нулями.
      Будущие даты — окна каталога. Отдельно согласованное плановое расписание
      показано в колонке прогноза, если доступно; оно не доказывает фактическое начало. Каталог не используется
      для оценки старых прогнозов и не подтверждает окончательное официальное решение.
      Колонка прогноза относится только к первоначальным записям по календарным окнам
      в выбранной выборке прогнозов (туры 18–30), не к архиву A5. Отсутствие записи
      не означает отсутствия матча. Вероятности относятся к моменту сохранения, не к текущим шансам.</p>
  </section>;
}
function TeamSummary({summary,team}:{summary:TeamForecastSummary|null;team:string}) {
  return <section className="panel informative">
    <h2>{clubName(team)} · Прогнозы команды</h2>
    {!summary?<p>Сводка недоступна: история неполна или содержит неоднозначные первоначальные записи.</p>:
      !summary.tracked?<p>Нет первоначальных прогнозов команды в выбранном контуре и фильтре.</p>:<>
        <p>Покрытие сохранённых матчей: <strong>{summary.forecasts}/{summary.tracked}</strong>
          {' · '}{percent(summary.forecasts/summary.tracked)} · Воздержания: {summary.abstentions}.</p>
        <h3>Будущие и текущие окна без результата</h3>
        <p>Есть прогноз для {summary.upcoming.forecasts} из {summary.upcoming.tracked} сохранённых матчей.</p>
        <div className="owner-market-grid">
          <div><small>Ожидаемые очки</small><strong>{decimal(summary.upcoming.expectedPoints,2)}</strong></div>
          <div><small>Ожидаемые голы за / против</small><strong>{decimal(summary.upcoming.expectedFor,2)} / {decimal(summary.upcoming.expectedAgainst,2)}</strong></div>
          <div><small>Средняя вероятность победы</small><strong>{percent(summary.upcoming.meanWinProbability)}</strong></div>
        </div>
        <h3>Предварительно оценённые матчи</h3>
        {!summary.evaluated.forecasts?<p>Нет допустимых результатов для сравнения с первоначальными прогнозами.</p>:
          <div className="owner-table-scroll"><table className="owner-table">
            <thead><tr><th>Матчей</th><th>Очки: модель / результат</th>
              <th>Голы за: модель / результат</th><th>Голы против: модель / результат</th></tr></thead>
            <tbody><tr><td>{summary.evaluated.forecasts}</td>
              <td>{decimal(summary.evaluated.expectedPoints,2)} / {summary.evaluated.actualPoints}</td>
              <td>{decimal(summary.evaluated.expectedFor,2)} / {summary.evaluated.actualFor}</td>
              <td>{decimal(summary.evaluated.expectedAgainst,2)} / {summary.evaluated.actualAgainst}</td>
            </tr></tbody>
          </table></div>}
        <p className="source-lab-note">Только первоначальные прогнозы по календарным окнам, без архива A5.
          Ожидаемые очки = 3 × вероятность победы + вероятность ничьей.
          Суммы относятся лишь к матчам с прогнозом, а не ко всему календарю или итоговой таблице.
          Результаты предварительные; сравнение не доказывает качество модели.</p>
      </>}
  </section>;
}
function MetricTable({rows,title}:{rows:Metrics[];title:string}) {
  return <section className="panel informative">
    <h2>{title}</h2>
    {!rows.length?<p>Нет доступного агрегата.</p>:<div className="owner-table-scroll"><table className="owner-table">
      <thead><tr><th>Выборка</th><th>Прогнозы / матчи</th><th>Воздержания</th><th>Оценено</th>
        <th>Log Loss</th><th>Brier</th><th>RPS</th></tr></thead>
      <tbody>{rows.map(m=><tr key={m.scope}>
        <th>{m.scope==='ALL_WINDOW_FIXTURES'||m.scope==='ALL_STORED_COHORTS'?'Все матчи контура':
          m.scope.replace('RPL_2026_27_R','Тур ')}</th>
        <td>{m.forecasts}/{m.tracked_fixtures} · {percent(m.forecast_coverage)}</td>
        <td>{m.abstentions}</td><td>{m.preliminary_scored}/{m.forecasts} · {percent(m.evaluated_forecast_fraction)}</td>
        {[['Log Loss',m.mean_log_loss,m.prior_log_loss,m.log_loss_delta],
          ['Brier',m.mean_brier,m.prior_brier,m.brier_delta],
          ['RPS',m.mean_rps,m.prior_rps,m.rps_delta]].map(([label,score,prior,delta])=>
          <td key={String(label)}>{decimal(score as number|null)}
            <small>База {decimal(prior as number|null)} · Δ {decimal(delta as number|null)}</small></td>)}
      </tr>)}</tbody>
    </table></div>}
    <p className="source-lab-note">Меньше — лучше. База сравнивается на тех же оценённых матчах.
      «—» означает отсутствие оценки, а не нулевую ошибку. Малые выборки не доказывают качество модели.
      Метрики относятся ко всему контуру/туру, не к выбранной команде.</p>
  </section>;
}
function ColdStartPanel({s}:{s:Snapshot}) {
  const originals=new Map(s.window_forecasts.filter(f=>f.revision===1).map(f=>[f.fixture_key,f]));
  return <section className="panel informative">
    <h2>Экспериментальные прогнозы для новых клубов</h2>
    <p>Cold-start использует нейтральную оценку силы клуба, которого нет в замороженной модели.
      Первоначальное воздержание остаётся неизменным. Эти прогнозы не входят в оценку базовой модели.</p>
    {s.cold_start_forecasts===undefined?<p>Отдельные прогнозы пока недоступны через этот интерфейс.</p>:
      !s.cold_start_forecasts.length?<p>В выбранной группе нет сохранённых экспериментальных прогнозов.</p>:
        <div className="owner-match-grid">{s.cold_start_forecasts.map(c=>{
          const f=originals.get(c.fixture_key);
          return <article className="panel owner-match" key={c.fixture_key}>
            <h3><a href={'#window-'+c.fixture_key}>{f?fixtureLabel(f):c.fixture_key}</a></h3>
            <p>Тур {c.round_number} · отдельный прогноз Cold-start</p>
            <div className="owner-probabilities">
              <div><small>П1</small><strong>{percent(c.home_win)}</strong></div>
              <div><small>Ничья</small><strong>{percent(c.draw)}</strong></div>
              <div><small>П2</small><strong>{percent(c.away_win)}</strong></div>
            </div>
            <p>Нейтральная оценка: {c.home_unseen?(f?clubName(f.home_club_key):'хозяева'):''}
              {c.home_unseen&&c.away_unseen?' и ':''}{c.away_unseen?(f?clubName(f.away_club_key):'гости'):''}.</p>
            <p>Запись: {displayTime(c.committed_at)}. Источник: {displayTime(c.observed_at)}.</p>
            {c.result_state==='AGREED'?<p>Предварительное совпадение источников: {c.result_home_goals}:{c.result_away_goals}.</p>:
              c.result_state?<p>{lifecycleLabel(c.result_state)}.</p>:<p>Согласованного результата пока нет.</p>}
            {c.result_committed_at&&<small>Запись наблюдения результата: {displayTime(c.result_committed_at)}</small>}
          </article>;
        })}</div>}
    <p>Не утверждён для публикации. Превосходство над базовыми методами проверяется отдельно.</p>
  </section>;
}
function CurrentFormPanel({s}:{s:Snapshot}){
  const originals=new Map(s.window_forecasts.filter(f=>f.revision===1).map(f=>[f.fixture_key,f]));
  const rows=s.current_form_forecasts;
  return <section className="panel informative">
    <h2>Прогнозы с учётом текущей формы</h2>
    <p>Динамический эксперимент использует согласованные результаты текущего сезона.
      Первоначальные прогнозы не перезаписываются. Показываются только сохранённые версии.</p>
    {rows===undefined?<p>История ещё недоступна через этот интерфейс.</p>:rows.length===0?
      <p>Нет сохранённых динамических прогнозов в выбранной группе.</p>:<>
      {rows.length>1000&&<p role="status">Показаны 1000 последних версий. Уточните тур или команду.</p>}
      <div className="owner-table-scroll"><table className="owner-table">
        <thead><tr><th scope="col">Матч и версия</th><th scope="col">Первоначальный прогноз</th>
          <th scope="col">С учётом формы</th><th scope="col">Время записи</th></tr></thead>
        <tbody>{rows.slice(0,1000).map(v=>{
          const f=originals.get(v.fixture_key);
          return <tr key={v.fixture_key+':'+v.revision}>
            <th scope="row"><a href={'#window-'+v.fixture_key}>{f?fixtureLabel(f):v.fixture_key}</a>
              <small>Динамическая версия {v.revision}</small></th>
            <td>П1 {percent(f?.home_win??null)} · Н {percent(f?.draw??null)} · П2 {percent(f?.away_win??null)}</td>
            <td><strong>П1 {percent(v.home_win)} · Н {percent(v.draw)} · П2 {percent(v.away_win)}</strong>
              <small>Ожидаемые голы: {decimal(v.expected_home,2)} : {decimal(v.expected_away,2)}</small></td>
            <td>{displayTime(v.committed_at)}<small>Срез входных данных: {displayTime(v.source_cut_at)}</small></td>
          </tr>;
        })}</tbody></table></div></>}
  </section>;
}
function RevisionHistory({s}:{s:Snapshot}) {
  const labels=new Map(s.window_forecasts.map(f=>[f.fixture_key,fixtureLabel(f)]));
  return <section className="panel informative">
    <h2>История наблюдений</h2>
    <h3>Регулярные проверки прогнозов</h3>
    {s.round_refreshes===undefined?<p>Журнал пока недоступен в этом интерфейсе.</p>:
      !s.round_refreshes.length?<p>В выбранной группе ещё нет сохранённых проверок.</p>:
        <><p>Проверка не является новой версией прогноза. Первоначальные вероятности сохраняются.</p>
          {s.round_refreshes.length>1000&&<p role="status">Показаны 1000 последних проверок. Уточните тур или команду.</p>}
          <div className="owner-table-scroll"><table className="owner-table"><thead>
            <tr><th scope="col">Матч</th><th scope="col">Проверка</th><th scope="col">Решение</th></tr></thead>
            <tbody>{s.round_refreshes.slice(0,1000).map(v=><tr key={v.fixture_key+':'+v.check_day}>
              <td><a href={'#window-'+v.fixture_key}>{labels.get(v.fixture_key)??v.fixture_key}</a></td>
              <td>{displayTime(v.checked_at)}<small>Источник: {displayTime(v.observed_at)}</small></td>
              <td>{roundRefreshLabel(v.status)}<small>{v.corroborated_schedule?'Расписание согласовано':'Календарное окно'}</small></td>
            </tr>)}</tbody></table></div></>}
    <h3>Расписание</h3>
    {!s.schedules.length?<p>Согласованных изменений расписания ещё нет.</p>:
      <div className="owner-table-scroll"><table className="owner-table"><thead>
        <tr><th>Матч</th><th>Версия</th><th>Дата / время</th><th>Наблюдение</th></tr></thead>
        <tbody>{s.schedules.slice(0,1000).map(v=><tr key={v.fixture_key+':'+v.revision}>
          <td>{labels.get(v.fixture_key)??v.fixture_key}</td><td>{v.revision}</td>
          <td>{v.scheduled_kickoff_at?displayTime(v.scheduled_kickoff_at):displayDay(v.agreed_local_day)+' · без часа'}</td>
          <td>{displayTime(v.committed_at)}</td></tr>)}</tbody></table></div>}
    <h3>Результаты</h3>
    {!s.results.length?<p>Наблюдений результатов ещё нет.</p>:
      <div className="owner-table-scroll"><table className="owner-table"><thead>
        <tr><th>Матч</th><th>Версия</th><th>Статус</th><th>Наблюдение</th></tr></thead>
        <tbody>{s.results.slice(0,1000).map(v=><tr key={v.fixture_key+':'+v.revision}>
          <td>{labels.get(v.fixture_key)??v.fixture_key}</td><td>{v.revision}</td>
          <td>{lifecycleLabel(v.state)} · {reasonLabel(v.reason)}
            {v.state==='AGREED'?' · '+v.home_goals+':'+v.away_goals:''}</td>
          <td>{displayTime(v.committed_at)}</td></tr>)}</tbody></table></div>}
    <p>Это история отдельных наблюдений, включая отменённые предыдущие оценки; не финальные результаты.
      Текущий статус показан в карточке матча.</p>
  </section>;
}
export default async function Page({searchParams}:{searchParams:Promise<Record<string,string|string[]|undefined>>}) {
  const params=await searchParams;
  const scope=parseOwnerScope(params);
  const catalogRound=parseCatalogRound(params);
  const data=await readOwnerAnalytics(scope);
  const s=data.state==='ready'?data.snapshot:null;
  const upcoming=s?s.window_forecasts.filter(f=>isUpcomingWindow(f,s.read_at)):[];
  const teamSummary=s?summarizeTeamForecasts(s.window_forecasts,scope,s.read_at):null;
  const archived=s?s.window_forecasts.filter(f=>!upcoming.includes(f)):[];
  const overflow=s&&[s.window_forecasts,s.strict_forecasts,s.schedules,s.results].some(v=>v.length>1000);
  return <>
    <PageHeading eyebrow="OWNER · RPL" title="Приватные прогнозы и аналитика"
      subtitle="РПЛ 2026/27 · Только владелец · Предварительные, неизменяемые прогнозы"/>
    <section className="panel informative">
      <p><a className="sources-method" href="/admin/prospective">Статус строгого M4 и источников ↗</a></p>
      {s?<><p>Чтение закрытой базы: {displayTime(s.read_at)}. Это время чтения, не время обновления источника.</p>
        <form className="owner-filter" method="get" action="/admin/analytics">
          <label>Тур прогнозов <select name="round" defaultValue={String(scope.round)}>
            <option value="0">Все туры</option>
            {Array.from({length:16},(_,i)=>i+15).map(n=><option key={n} value={n}>{n}</option>)}
          </select></label>
          <label>Тур каталога <select name="catalog_round" defaultValue={String(catalogRound)}>
            <option value="0">Все туры</option>
            {Array.from({length:30},(_,i)=>i+1).map(n=><option key={n} value={n}>{n}</option>)}
          </select></label>
          <label>Команда <select name="team" defaultValue={scope.team}>
            <option value="">Все команды</option>
            {Object.entries(CLUBS).sort((a,b)=>a[1].localeCompare(b[1],'ru')).map(([id,name])=>
              <option key={id} value={id}>{name}</option>)}
          </select></label>
          <button type="submit">Показать</button>
          <a className="sources-method" href="/admin/analytics?team=zenit">Только Зенит</a>
        </form></>:<p>{data.state==='not_configured'?
          'Приватная аналитика ещё не настроена. Прогнозы остаются в защищённой базе.':
          'Не удалось безопасно прочитать приватные данные. Числа не подставляются; попробуйте позже.'}</p>}
      {overflow&&<p role="status">Достигнут предел 1000 записей. Выберите тур или команду, чтобы увидеть оставшуюся историю.</p>}
    </section>
    {s&&<>
      <CurrentCatalogPanel catalog={s.current_catalog} readAt={s.read_at} scope={scope} catalogRound={catalogRound} forecasts={s.window_forecasts}/>
      <TeamSummary summary={teamSummary} team={scope.team||'zenit'}/>
      <section><h2>Записи прогнозов для будущих окон · {upcoming.length}</h2>
        {!upcoming.length?<p>В выбранной выборке нет сохранённых записей прогнозов для будущих окон. Сверьте календарь выше.</p>:
          <div className="owner-match-grid">{upcoming.slice(0,1000).map(f=><MatchCard
            key={'window:'+f.fixture_key+':'+f.revision} f={f} evidence={matchUpdateEvidence(s,f)}/>)}</div>}
      </section>
      <ColdStartPanel s={s}/>
      <CurrentFormPanel s={s}/>
      <ColdStartAccuracy metrics={s.cold_start_metrics}/>
      <CurrentFormAccuracy rows={s.current_form_metrics}/>
      <CalendarContextCoveragePanel rows={s.rpl_rest_coverage}/>
      <MetricTable rows={s.window_metrics} title="Оценка прогнозов по календарным окнам"/>
      {s.window_metrics.length>0&&<section className="panel informative"><h3>Исключения и ожидание</h3>
        {s.window_metrics.filter(m=>m.scope==='ALL_WINDOW_FIXTURES').map(m=>
          <p key={m.scope}>Не оценено: {m.not_scored}; ожидают наблюдения: {m.pending};
            {' '}спорные: {m.unresolved}; исключённые: {m.adverse}.</p>)}</section>}
      <MetricTable rows={s.strict_metrics} title="Отдельный предварительный агрегат A5 / R15"/>
      {s.strict_metrics.map(m=><p key={m.scope} className="source-lab-note">{m.scope}: исключено из оценки {m.excluded_forecasts} прогнозов.</p>)}
      <section><h2>История прогнозов</h2>
        {!archived.length&&!s.strict_forecasts.length?<p>Нет исторических записей в выбранной выборке.</p>:
          <div className="owner-match-grid">{archived.slice(0,1000).map(f=><MatchCard
            key={'window:'+f.fixture_key+':'+f.revision} f={f} evidence={matchUpdateEvidence(s,f)}/>)}
            {s.strict_forecasts.slice(0,1000).map(f=><MatchCard
              key={'strict:'+f.fixture_key+':'+f.revision} f={f}/>)}</div>}
      </section>
      <RevisionHistory s={s}/>
    </>}
    <p className="source-lab-note">Частный аналитический инструмент. Модель не утверждена для публикации.
      Предварительное совпадение источников не является строгой финальной оценкой A6.</p>
  </>;
}
