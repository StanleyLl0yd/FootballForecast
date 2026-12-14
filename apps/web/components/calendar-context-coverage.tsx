import 'server-only';
import type {CalendarContextCoverage} from '@/lib/owner-analytics-contract';

const labels:Record<CalendarContextCoverage['stage'],string>={
  ALL_RECHECKS:'Все проверки', FIRST_RECHECK:'Первая проверка', LATEST_RECHECK:'Последняя проверка',
};

export function CalendarContextCoveragePanel({rows}:{rows:CalendarContextCoverage[]|undefined}){
  return <section className="panel informative">
    <h2>Интервалы между матчами РПЛ: покрытие данных</h2>
    <p>Проверяется календарный интервал после предыдущего подтверждённого матча РПЛ для каждой
      команды. Это не время физического восстановления: кубки, сборные, тренировки и поездки не учтены.</p>
    {rows===undefined?<p>Отчёт ещё недоступен через этот интерфейс.</p>:
      rows.every(r=>r.rechecks===0)?<p>В выбранной группе пока нет подходящих проверок базового прогноза.</p>:
      <div className="owner-table-scroll"><table className="owner-table">
        <thead><tr><th scope="col">Группа</th><th scope="col">Проверки</th><th scope="col">Матчи</th>
          <th scope="col">Сохранено</th><th scope="col">Нет записи</th><th scope="col">Обе команды</th>
          <th scope="col">Одна команда</th><th scope="col">Неизвестны обе</th></tr></thead>
        <tbody>{rows.map(r=><tr key={r.stage}><th scope="row">{labels[r.stage]}</th>
          <td>{r.rechecks}</td><td>{r.distinct_fixtures}</td><td>{r.captured}</td><td>{r.not_captured}</td>
          <td>{r.both_known}</td><td>{r.one_known}</td><td>{r.neither_known}</td>
        </tr>)}</tbody>
      </table></div>}
    <p>Отсутствие записи включает проверки до активации сбора и не означает ошибку.
      Неизвестный интервал не равен нулю. Первые и последние проверки выбираются по времени,
      независимо от доступности фактора. Покрытие не является измерением точности;
      этот фактор пока не изменяет вероятности.</p>
  </section>;
}
