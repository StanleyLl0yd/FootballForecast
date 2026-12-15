import 'server-only';
import {decimal,type ColdStartMetrics} from '@/lib/owner-analytics-contract';

export function ColdStartAccuracy({metrics:m}:{metrics:ColdStartMetrics|undefined}){
  return <section className="panel informative">
    <h2>Точность Cold-start</h2>
    <p>Отдельные экспериментальные прогнозы для неизвестных замороженной модели клубов.
      На одних и тех же допустимых результатах сравниваются Cold-start, нейтральная модель
      лиги и равные вероятности. Исходные отказы не изменяются.</p>
    {!m?<p>Отчёт ещё недоступен через этот интерфейс.</p>:<>
      <p>Исходные отказы из-за неизвестного клуба: {m.potential_targets}; сохранено отдельных
        прогнозов: {m.captured}; без прогноза: {m.not_captured}.
        {' '}Оценено: {m.scored}; ожидание: {m.pending}; спорные: {m.unresolved};
        {' '}исключённые: {m.adverse}; с исправлениями: {m.corrected}.</p>
      {m.scored===0?<p>Оценённых матчей пока нет.</p>:<>
        <div className="owner-table-scroll"><table className="owner-table">
          <thead><tr><th scope="col">Ошибка (меньше — лучше)</th><th scope="col">Cold-start</th>
            <th scope="col">Лига</th><th scope="col">1/3</th></tr></thead>
          <tbody>{([
            ['Log Loss',m.cold_ll,m.league_ll,m.uniform_ll],
            ['Brier',m.cold_brier,m.league_brier,m.uniform_brier],
            ['RPS',m.cold_rps,m.league_rps,m.uniform_rps],
          ] as const).map(([label,c,l,u])=><tr key={label}><th scope="row">{label}</th>
            <td>{decimal(c)}</td><td>{decimal(l)}</td><td>{decimal(u)}</td></tr>)}</tbody>
        </table></div>
        <p>Выигрыш Log Loss (база минус Cold-start): против лиги {decimal(m.league_ll_gain)}
          {m.league_gain_approx_halfwidth!==null&&<> ±{decimal(m.league_gain_approx_halfwidth)}</>};
          {' '}против 1/3 {decimal(m.uniform_ll_gain)}
          {m.uniform_gain_approx_halfwidth!==null&&<> ±{decimal(m.uniform_gain_approx_halfwidth)}</>}.</p>
        <p>Приблизительные 95%-е интервалы не учитывают зависимость матчей.
          Оценка предварительная, не финальная и не означает утверждение модели.</p>
      </>}
    </>}
  </section>;
}
