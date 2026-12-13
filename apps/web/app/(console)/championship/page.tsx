import 'server-only';
import Link from 'next/link';
import {PageHeading} from '@/components/empty-state';
import {readOwnerAnalytics} from '@/lib/owner-analytics';
import {CLUBS,catalogEntries,catalogFactLabel,clubName,displayDay,displayTime,
  parseCatalogRound,parseOwnerScope,provisionalStandings} from '@/lib/owner-analytics-contract';

export const dynamic='force-dynamic';
export const revalidate=0;

export default async function Championship({searchParams}:{searchParams:Promise<Record<string,string|string[]|undefined>>}){
  const params=await searchParams;
  const round=parseCatalogRound(params),team=parseOwnerScope(params).team;
  const data=await readOwnerAnalytics({round:0,team:''});
  const snapshot=data.state==='ready'?data.snapshot:null;
  const c=snapshot?.current_catalog;
  const standings=snapshot?provisionalStandings(snapshot):null;
  const entries=c?catalogEntries(c).filter(({fact:f})=>
    (!round||f.round_number===round)&&(!team||f.home===team||f.away===team))
    .sort((a,b)=>a.fact.round_number-b.fact.round_number||a.fact.window_start.localeCompare(b.fact.window_start)):[];
  return <>
    <PageHeading eyebrow="РПЛ · 2026/27" title="Чемпионат" subtitle="Таблица, календарь и результаты · только владелец"/>
    {!c||!snapshot?<section className="panel informative"><h2>Каталог недоступен</h2>
      <p>Не удалось безопасно прочитать закрытые данные. <Link href="/matches">Публичный каталог</Link> может отставать.</p>
      </section>:<>
      <section className="panel informative"><h2>Расчётная турнирная таблица</h2>
        <p>По согласованным счетам. Основное наблюдение: {displayTime(c.observed_at)}.
          {' '}Покрытие календаря {catalogEntries(c).length}/240, дополнений {c.supplements?.length??0}.</p>
        {standings?<div className="owner-table-scroll"><table className="owner-table">
          <caption>Предварительно: очки, разница мячей, забитые мячи. Без официальных дополнительных критериев и санкций.</caption>
          <thead><tr>{['Команда','И','В','Н','П','ГЗ','ГП','РМ','О'].map(label=><th key={label} scope="col">{label}</th>)}</tr></thead>
          <tbody>{standings.map(t=><tr key={t.team}><th scope="row"><Link href={`/admin/analytics?team=${t.team}`}>{clubName(t.team)}</Link></th>
            <td>{t.played}</td><td>{t.wins}</td><td>{t.draws}</td><td>{t.losses}</td>
            <td>{t.goalsFor}</td><td>{t.goalsAgainst}</td><td>{t.goalsFor-t.goalsAgainst}</td><td><strong>{t.points}</strong></td></tr>)}</tbody>
        </table></div>:<p role="status">Таблица не рассчитана: неполный календарь, неизвестный прошедший результат или конфликт наблюдений.</p>}
        <p>Не официальная таблица РПЛ. Источники могут отставать; места при равенстве очков не удостоверены.</p>
      </section>
      <section className="panel informative"><h2>Календарь и результаты</h2>
        <form className="owner-filter" method="get" action="/championship">
          <label>Тур<select name="catalog_round" defaultValue={String(round)}><option value="0">Все</option>
            {Array.from({length:30},(_,i)=>i+1).map(n=><option key={n} value={n}>{n}</option>)}</select></label>
          <label>Команда<select name="team" defaultValue={team}><option value="">Все</option>
            {Object.entries(CLUBS).sort((a,b)=>a[1].localeCompare(b[1],'ru')).map(([key,name])=>
              <option key={key} value={key}>{name}</option>)}</select></label>
          <button type="submit">Показать</button>
        </form>
        <p>Записей в выбранной группе: {entries.length}. Неизвестное время не заменяется фиктивным.</p>
        {entries.length>0?<div className="owner-table-scroll"><table className="owner-table">
          <thead><tr><th scope="col">Тур</th><th scope="col">Дата / окно</th><th scope="col">Матч</th>
            <th scope="col">Счёт и статус</th></tr></thead>
          <tbody>{entries.map(({fact:f,evidence})=><tr key={f.home+':'+f.away}>
            <td>{f.round_number}</td><td>{displayDay(f.window_start)}{f.window_end!==f.window_start?' — '+displayDay(f.window_end):''}</td>
            <th scope="row">{clubName(f.home)} — {clubName(f.away)}</th>
            <td>{f.home_goals!==null?<strong>{f.home_goals}:{f.away_goals}</strong>:null}
              <small>{catalogFactLabel(f,snapshot.read_at)}{evidence?' · Дополнение '+displayDay(evidence.reviewed_on):''}</small>
              {evidence&&<small><a href={evidence.source_a} rel="noreferrer noopener" target="_blank">Источник 1</a>
                {' · '}<a href={evidence.source_b} rel="noreferrer noopener" target="_blank">Источник 2</a></small>}</td>
          </tr>)}</tbody></table></div>:<p>Нет согласованных записей для выбранных фильтров.</p>}
        <p><Link href={`/admin/analytics?catalog_round=${round}&team=${team}`}>Прогнозы и история ↗</Link></p>
      </section>
    </>}
  </>;
}
