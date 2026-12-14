import 'server-only';
import Link from 'next/link';
import {PageHeading} from '@/components/empty-state';
import {catalogEntries,catalogForecastStatus,clubName,displayDay,displayTime,
  nearestCatalogRound,percent,reasonLabel,summarizeCatalogTeam,type Snapshot} from '@/lib/owner-analytics-contract';

export function OwnerHome({snapshot:s}:{snapshot:Snapshot|null}){
  const c=s?.current_catalog;
  const round=c&&s?nearestCatalogRound(c,s.read_at):null;
  const matches=c&&round!==null?catalogEntries(c).filter(({fact:f})=>f.round_number===round):[];
  const team=c?summarizeCatalogTeam(c,'zenit'):null;
  return <>
    <PageHeading eyebrow="РОССИЙСКАЯ ПРЕМЬЕР-ЛИГА" title="Футбольная аналитика"
      subtitle="Личный кабинет · ближайший тур, прогнозы и Зенит"/>
    {!c||!s?<section className="panel informative"><h2>Данные недоступны</h2>
      <p>Не удалось безопасно прочитать актуальный закрытый каталог. Показатели не подменяются публичными или нулями.</p>
      <p><Link href="/admin/analytics">Открыть прогнозы</Link></p></section>:<>
      <section className="panel informative">
        <h2>{round===null?'Ближайший тур не определён':`Ближайший тур · ${round}`}</h2>
        <p>Календарь: {catalogEntries(c).length}/240. Основное наблюдение: {displayTime(c.observed_at)}.
          {' '}Дополнений: {c.supplements?.length??0}. Это не онлайн-лента.</p>
        <p>Прогнозы рассчитаны отдельно от фактического каталога. Вероятности не публикуются.</p>
        {matches.length>0&&<div className="owner-table-scroll"><table className="owner-table">
          <caption>Матчи ближайшего тура и первоначальные прогнозы</caption>
          <thead><tr><th scope="col">Матч</th><th scope="col">Дата или окно</th><th scope="col">Прогноз / результат</th></tr></thead>
          <tbody>{matches.map(({fact:f,evidence})=>{
            const v=catalogForecastStatus(f,s.window_forecasts,{round:0,team:''});
            return <tr key={f.home+':'+f.away}><th scope="row">{clubName(f.home)} — {clubName(f.away)}</th>
              <td>{displayDay(f.window_start)}{f.window_end!==f.window_start?' — '+displayDay(f.window_end):''}
                <small>{evidence?'Дополнение к календарю · '+displayDay(evidence.reviewed_on):'Основное наблюдение'}</small></td>
              <td>{f.home_goals!==null&&f.away_goals!==null?<strong>{f.home_goals}:{f.away_goals}</strong>:
                v.state==='FORECAST'?<><strong>П1 {percent(v.original.home_win)} · Н {percent(v.original.draw)} · П2 {percent(v.original.away_win)}</strong>
                  <small>Первоначальный прогноз · {displayTime(v.original.committed_at)}</small></>:
                v.state==='ABSTAIN'?<>Воздержание: {reasonLabel(v.original.abstention_reason)}</>:
                v.state==='NOT_CAPTURED'?'Нет сохранённого прогноза':v.state==='OUTSIDE_SCOPE'?'Вне выборки прогнозов':'История требует уточнения'}</td>
            </tr>;
          })}</tbody></table></div>}
        <p><Link className="sources-method" href={round===null?'/admin/analytics':`/admin/analytics?round=${round}&catalog_round=${round}`}>Все прогнозы тура ↗</Link>
          {' · '}<Link href="/championship">Чемпионат ↗</Link></p>
      </section>
      {team&&<section className="panel informative"><h2>Зенит</h2>
        <p>{team.played} согласованных результатов · {team.points} очков по сохранённым счетам ·
          {' '}{team.goalsFor}:{team.goalsAgainst} голы.</p>
        <p>Победы {team.wins} · ничьи {team.draws} · поражения {team.losses}.</p>
        <p>Расчёт по каталогу, не официальная турнирная таблица.</p>
        <p><Link className="sources-method" href="/admin/analytics?team=zenit">Аналитика Зенита ↗</Link></p>
      </section>}
    </>}
    <section className="panel informative"><h2>Качество прогнозирования</h2>
      <p>Действующая приватная модель, проверяемые метрики и ограничения.</p>
      <p><Link className="sources-method" href="/models">Модели и точность ↗</Link></p></section>
  </>;
}
