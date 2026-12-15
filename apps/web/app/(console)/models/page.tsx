import 'server-only';
import Link from 'next/link';
import {PageHeading} from '@/components/empty-state';
import {ownerAccess} from '@/lib/auth';
import {readOwnerAnalytics} from '@/lib/owner-analytics';
import {decimal,displayTime,percent,type Metrics} from '@/lib/owner-analytics-contract';
import {selectModelAccuracy} from '@/lib/model-accuracy';
import {CurrentFormAccuracy} from '@/components/current-form-accuracy';
import {ColdStartAccuracy} from '@/components/cold-start-accuracy';
import {CalendarContextCoveragePanel} from '@/components/calendar-context-coverage';

export const dynamic='force-dynamic';
export const revalidate=0;

function AccuracyPanel({title,metrics}:{title:string;metrics:Metrics|null}) {
  return <section className="panel informative">
    <h3>{title}</h3>
    {!metrics?<p>Нет доступного отчёта по этой выборке.</p>:<>
      <p>Прогнозы: <strong>{metrics.forecasts} из {metrics.tracked_fixtures}</strong> ·
        покрытие {percent(metrics.forecast_coverage)} · воздержания {metrics.abstentions}.</p>
      <p>Оценено {metrics.preliminary_scored} из {metrics.forecasts} прогнозов
        ({percent(metrics.evaluated_forecast_fraction)}).</p>
      {metrics.preliminary_scored===0?<p>Пока нет оценённых прогнозов в этой выборке.</p>:
        <div className="owner-table-scroll"><table className="owner-table">
          <caption>Ошибки вероятностных прогнозов: меньше — лучше</caption>
          <thead><tr><th scope="col">Метрика</th><th scope="col">Модель</th>
            <th scope="col">База</th><th scope="col">Разница</th></tr></thead>
          <tbody>{[
            ['Log Loss',metrics.mean_log_loss,metrics.prior_log_loss,metrics.log_loss_delta],
            ['Brier',metrics.mean_brier,metrics.prior_brier,metrics.brier_delta],
            ['RPS',metrics.mean_rps,metrics.prior_rps,metrics.rps_delta],
          ].map(([label,score,prior,delta])=><tr key={String(label)}>
            <th scope="row">{label}</th><td>{decimal(score as number|null)}</td>
            <td>{decimal(prior as number|null)}</td><td>{decimal(delta as number|null)}</td>
          </tr>)}</tbody>
        </table></div>}
      <p className="source-lab-note">База сравнивается на тех же оценённых матчах.
        Отрицательная разница означает меньшую ошибку модели. Малые выборки не доказывают превосходство.</p>
    </>}
  </section>;
}

export default async function Page(){
  // Anonymous/non-owner visitors receive descriptive content only. The reader
  // independently requires the owner and the RPC checks the live session.
  let isOwner=false;
  try {isOwner=await ownerAccess();} catch { /* Fail closed. */ }
  const data=isOwner?await readOwnerAnalytics({round:0,team:''}):null;
  const snapshot=data?.state==='ready'?data.snapshot:null;
  const accuracy=snapshot?selectModelAccuracy(snapshot):null;
  return <>
    <PageHeading eyebrow="РПЛ · ПРОГНОЗИРОВАНИЕ" title="Модели и точность"
      subtitle="Как рассчитываются прогнозы и насколько хорошо они работают."/>
    <section className="panel informative">
      <h2>Poisson · действующая приватная модель</h2>
      <p>Оценивает силу атаки и защиты команд отдельно дома и в гостях.
        Рассчитывает ожидаемые голы, вероятности победы, ничьей и поражения,
        вероятные счета, тоталы и обе забьют.</p>
      <div className="stat-grid">
        <div className="stat"><span>Исторический архив</span><strong>7 сезонов</strong>
          <small>2018/19–2024/25</small></div>
        <div className="stat"><span>Матчей в архиве</span><strong>1 680</strong>
          <small>До исключений непригодных записей</small></div>
        <div className="stat"><span>Обучающая выборка</span><strong>1 673</strong>
          <small>26 клубов · 7 исключений</small></div>
      </div>
      <p>Прогнозы рассчитываются и сохраняются для владельца. Публичная публикация запрещена.
        Оценка на будущих матчах продолжается; точность и превосходство над рынком пока не доказаны.</p>
      <p><Link className="sources-method" href="/admin/analytics">Открыть приватные прогнозы ↗</Link></p>
    </section>
    <div className="panel-grid">
      <section className="panel informative">
        <h2>Что учитывается</h2>
        <ul><li>Исторические результаты и голы.</li><li>Сила атаки и защиты.</li>
          <li>Домашнее поле и выездная статистика.</li><li>Регуляризация для малых выборок.</li></ul>
      </section>
      <section className="panel informative">
        <h2>Что ещё не влияет на прогноз</h2>
        <p>Основная модель остаётся фиксированной. Травмы, составы, тренеры, трансферы, отдых и погода
          будут включаться после проверки доступности и измерения полезности.
          Динамические обновления T−60 и T−1 ещё не работают.</p>
      </section>
    </div>
    <section className="panel informative">
      <h2>Альтернативные модели</h2>
      <div className="owner-table-scroll"><table className="owner-table">
        <thead><tr><th scope="col">Подход</th><th scope="col">Состояние</th></tr></thead>
        <tbody>
          <tr><th scope="row">Poisson с текущей формой</th><td>Отдельный динамический эксперимент развёрнут; качество проверяется на будущих матчах.</td></tr>
          <tr><th scope="row">Cold-start</th><td>Отдельная перспективная проверка развёрнута; не заменяет основную модель.</td></tr>
          {['Poisson с временным затуханием','Dixon–Coles','Venue-pooled Poisson','Elo–Davidson'].map(name=>
            <tr key={name}><th scope="row">{name}</th><td>Историческое сравнение проведено; победитель не установлен.</td></tr>)}
        </tbody>
      </table></div>
      <p>Историческое исследование не равно независимой оценке будущих матчей.
        Неизвестные данные не заменяются догадками. Повторное использование контрольного сезона 2025/26 запрещено.</p>
    </section>
    <section id="accuracy" className="panel informative">
      <h2>Точность прогнозов</h2>
      {snapshot?<p>Чтение закрытой базы: {displayTime(snapshot.read_at)}. Это время чтения, не время обновления данных.</p>:
        isOwner?<p role="status">Не удалось безопасно прочитать приватные метрики. Числа не подставляются.</p>:
          <p>Реальные метрики и прогнозы доступны владельцу. <Link href="/login">Войти через GitHub</Link>.</p>}
      <p>Log Loss сильнее штрафует уверенные ошибки; Brier измеряет квадратичную ошибку вероятностей;
        RPS учитывает порядок исходов. Все три показателя тем лучше, чем меньше их значения.</p>
      <p>Оценки разных контуров не объединяются. Предварительные результаты не означают строгую финальную оценку.</p>
    </section>
    {accuracy&&<div className="panel-grid">
      <AccuracyPanel title="Прогнозы по календарным окнам" metrics={accuracy.window}/>
      <AccuracyPanel title="Отдельная контрольная выборка R15" metrics={accuracy.strict}/>
    </div>}
    {snapshot&&<>
      <ColdStartAccuracy metrics={snapshot.cold_start_metrics}/>
      <CurrentFormAccuracy rows={snapshot.current_form_metrics}/>
      <CalendarContextCoveragePanel rows={snapshot.rpl_rest_coverage}/>
    </>}
    <section className="panel informative">
      <h2>Подробнее</h2>
      <p><Link className="sources-method" href="/admin/research">Администрирование · исследования и доказательства ↗</Link></p>
      <p><Link className="sources-method" href="/admin/prospective">Статус проверки качества и источников ↗</Link></p>
    </section>
  </>;
}
