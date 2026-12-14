import 'server-only';
import {decimal,type CurrentFormMetric} from '@/lib/owner-analytics-contract';

export function CurrentFormAccuracy({rows}:{rows:CurrentFormMetric[]|undefined}){
  return <section className="panel informative">
    <h2>Точность модели с текущей формой</h2>
    <p>Первые и последние сохранённые версии сравниваются отдельно с первоначальным Poisson
      на тех же оценённых матчах. Выбор версии не зависит от исхода.</p>
    {rows===undefined?<p>Отчёт ещё недоступен через этот интерфейс.</p>:
      rows.length===0?<p>Нет первоначальных прогнозов в выбранной группе.</p>:
      rows.map(m=><div key={m.stage}>
        <h3>{m.stage==='FIRST'?'Первая динамическая версия':'Последняя динамическая версия'}</h3>
        <p>Сохранено для {m.captured} из {m.potential_targets} матчей с базовым прогнозом.
          {' '}Оценено {m.scored}; ожидание {m.pending}; спорные {m.unresolved}; исключённые {m.adverse}.</p>
        {m.scored===0?<p>Оценённых матчей пока нет.</p>:
          <><div className="owner-table-scroll"><table className="owner-table">
            <thead><tr><th scope="col">Ошибка (меньше — лучше)</th><th scope="col">Poisson</th><th scope="col">Текущая форма</th></tr></thead>
            <tbody>{[
              ['Log Loss',m.baseline_ll,m.challenger_ll],['Brier',m.baseline_brier,m.challenger_brier],
              ['RPS',m.baseline_rps,m.challenger_rps],
            ].map(([label,b,c])=><tr key={String(label)}><th scope="row">{label}</th>
              <td>{decimal(b as number|null)}</td><td>{decimal(c as number|null)}</td></tr>)}</tbody>
          </table></div>
          <p>Выигрыш Log Loss (база минус модель): {decimal(m.paired_ll_gain)}.
            {m.paired_gain_approx_95pct_halfwidth!==null&&<> Приблизительный 95%-й интервал: ±{decimal(m.paired_gain_approx_95pct_halfwidth)}.</>}</p></>}
      </div>)}
    <p>Группы первой и последней версий могут различаться. Нельзя сравнивать горизонты по разным матчам.
      Интервал не учитывает зависимость матчей; оценка предварительная, не финальная.</p>
  </section>;
}
