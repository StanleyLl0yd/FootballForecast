import 'server-only';
import {requireOwner} from '@/lib/auth';
import {PageHeading} from '@/components/empty-state';
import {inspectRecordedM4OwnerStatus} from '@/lib/m4-owner-status.mjs';
import recorded from '../../../../../../docs/M4_OWNER_AGGREGATE_2026-11-24.json';

export const dynamic = 'force-dynamic';

export default async function Page(){
  await requireOwner();
  const summary = inspectRecordedM4OwnerStatus(recorded);
  return <>
    <PageHeading eyebrow="OWNER · M4" title="Приватный проспективный контроль"
      subtitle="Только владелец. Датированный статус предварительных прогнозов и строгого M4; не мониторинг в реальном времени."/>
    <section className="panel informative">
      <h2>R18 · Предварительные прогнозы · 09.12.2026</h2>
      <p>Проверенный рабочий цикл сохраняет прогнозы до публикации точного времени
        начала матчей. Уточнение расписания и предварительная оценка отдельных
        результатов активированы; реальные результаты появятся после игр.</p>
      <p>Точный час начала не придуман. Прогнозы, включая «Зенит», остаются в закрытой
        базе. Дата и время здесь — сведения о проверенных запусках, а не текущие данные.</p>
      <p><a href="https://github.com/StanleyLl0yd/FootballForecast/actions/runs/48255303998"
        rel="noreferrer">Первый цикл прогнозирования ↗</a>
        {' · '}<a href="https://github.com/StanleyLl0yd/FootballForecast/actions/runs/48274546576"
          rel="noreferrer">Проверка цикла оценки ↗</a></p>
      <p><a className="sources-method" href="/admin/analytics">Приватный кабинет прогнозов и метрик ↗</a></p>
      <h3>Приватные отчёты</h3>
      <p>Готовые запросы только для чтения через действующее закрытое подключение к базе
        (в том числе через подключённый Supabase в ChatGPT):</p>
      <ul>
        <li><a href="https://github.com/StanleyLl0yd/FootballForecast/blob/main/research/sql/m4_owner_window_forecasts.sql"
          rel="noreferrer">Прогнозы, вероятные счета, тоталы, BTTS и состояние матча ↗</a></li>
        <li><a href="https://github.com/StanleyLl0yd/FootballForecast/blob/main/research/sql/m4_owner_window_evaluation.sql"
          rel="noreferrer">Покрытие и предварительные метрики по турам ↗</a></li>
        <li><a href="https://github.com/StanleyLl0yd/FootballForecast/blob/main/research/sql/m4_owner_window_schedule_history.sql"
          rel="noreferrer">История подтверждений расписания ↗</a></li>
      </ul>
      <p className="source-lab-note">Веб-приложение не читает закрытые прогнозы и не получает
        дополнительных разрешений. Строгий A6 остаётся отдельным критерием.</p>
    </section>
    <section className="panel informative">
      <h2>R15 · Предварительная оценка · 07.12.2026</h2>
      <p>Защищённый цикл предматчевого прогноза, получения результатов, расчёта
        и сохранения агрегата завершён. Ниже зафиксированная проверка, а не текущий запрос к базе.</p>
      <div className="stat-grid">
        <div className="stat"><span>Приватные агрегаты</span><strong>1</strong>
          <small>Запись подтверждена независимым SELECT-only после успешного запуска.</small></div>
        <div className="stat"><span>Неизменяемые записи A5</span><strong>8 / 8 / 8</strong>
          <small>Предматчевые записи, time proofs и shadow-записи сохранены.</small></div>
        <div className="stat"><span>FORCE RLS · таблицы M4</span><strong>5/5</strong>
          <small>Клиентских grants: 0. Приватная запись не открыта веб-приложению.</small></div>
        <div className="stat"><span>Критерии M4</span><strong>5/8</strong>
          <small>Предварительная оценка выполнена; строгие A6–A8 открыты.</small></div>
      </div>
      <p>Log Loss, Brier, RPS и сравнение с базовой моделью сохранены в приватной БД.
        Численные метрики и число оценённых прогнозов здесь не выводятся.
        Один небольшой предварительный набор не доказывает качество модели.</p>
      <p><a href="https://github.com/StanleyLl0yd/FootballForecast/actions/runs/47818483438"
        rel="noreferrer">Успешная защищённая оценка R15 ↗</a>
        {' · '}<a href="https://github.com/StanleyLl0yd/FootballForecast/issues/304#issuecomment-7481799695"
          rel="noreferrer">Проверка сохранения и ограничений ↗</a></p>
      <p className="source-lab-note">Следующий строгий цикл: будущий тур с подтверждёнными
        минутами начала матчей. Отдельный предварительный цикл уже действует. Строгий допуск результатов, утверждение модели и публикация
        не разрешены; завершённый R15 не используется для настройки модели.</p>
    </section>
    {!summary ? <section className="panel informative">
      <h2>Подтверждение недействительно</h2>
      <p>Агрегатный снимок не прошёл проверку. Статус не определён; никаких действий не разрешено.</p>
    </section> : <>
      <section className="panel informative">
        <h2>Архив A5 · состояние на {summary.recordedDate}</h2>
        <p>Сведения из защищённых запусков и проверок базы на указанную дату.
          Текущая база, статусы GitHub и результаты матчей здесь не запрашиваются.</p>
        <div className="stat-grid">
          <div className="stat"><span>Критерии M4</span>
            <strong>{summary.gatesAccepted}/{summary.gatesTotal}</strong>
            <small>A1–A5 приняты; A6–A8 открыты.</small></div>
          <div className="stat"><span>Предматчевые записи</span>
            <strong>{summary.captures}</strong><small>Подписанные подтверждения: {summary.timeProofs}</small></div>
          <div className="stat"><span>Закрытые shadow-записи</span>
            <strong>{summary.shadowEntries}</strong>
            <small>FORECAST: {summary.forecast}; ABSTAIN: {summary.abstain}</small></div>
          <div className="stat"><span>Наблюдение клубных источников</span>
            <strong>{summary.clubBodies}/8</strong>
            <small>Только байты и время получения, не статус результата.</small></div>
          <div className="stat"><span>Публичные прогнозы / результаты</span>
            <strong>{summary.publicForecasts} / {summary.publicOutcomes}</strong>
            <small>Публикация и утверждение модели не разрешены.</small></div>
          <div className="stat"><span>FORCE RLS · таблицы M4</span>
            <strong>{summary.forceRlsM4Tables}</strong>
            <small>Таблицы A6 на дату снимка: {summary.a6Tables}. Это архивное состояние.</small></div>
        </div>
        <p><a href={summary.captureRun} rel="noreferrer">Предматчевый защищённый запуск ↗</a>
          {' · '}<a href={summary.clubRun} rel="noreferrer">Проверка клубных источников ↗</a></p>
        <p className="source-lab-note">Коммит проверки: <code>{summary.codeSha}</code></p>
      </section>
      <section className="panel informative">
        <h2>A6 · Допуск результатов</h2>
        <p>Официальное подтверждение фактической игры и решений КДК ещё не завершено.
          Предварительный агрегат R15 сохранён отдельно; это не строгая финальная оценка. ABSTAIN никогда не оценивается.</p>
        <p><a href={summary.blocker} rel="noreferrer">Блокер A6 ↗</a>
          {' · '}<a href={summary.milestone} rel="noreferrer">Критерии M4 ↗</a></p>
        <h3>A7 · Управление и отчёты</h3>
        <p>Первый экран только для чтения. Запуск задач из браузера,
          выдача индивидуальных прогнозов и отчёты по «Зениту» непосредственно в браузере пока недоступны;
          защищённые отчёты выше позволяют получить актуальные данные через действующее приватное подключение.</p>
        <p>Не показаны вероятности, исходные данные, приватные идентификаторы,
          токены или метрики. Данные 2025/26 не запрашиваются.</p>
      </section>
    </>}
  </>;
}
