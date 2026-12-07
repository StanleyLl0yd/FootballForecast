import {requireOwner} from '@/lib/auth';
import {PageHeading} from '@/components/empty-state';
import {M2CandidateReplay} from '@/components/m2-candidate-replay';
import {ResearchLockViewer} from '@/components/research-lock-viewer';
import {M2AnchorRequestViewer} from '@/components/m2-anchor-request-viewer';
import {readM2TrainOnlyRun,readM2PublicSourcesRun,readM2OpenFootballTrainRun} from '@/lib/m2-run-status';
import {summarizeM2OwnerEvidence} from '@/lib/m2-owner-research.mjs';
import {inspectM2OpenFootballReplay} from '@/lib/m2-openfootball-evidence.mjs';
import {inspectM2ProtectedPrivateEscrow} from '@/lib/m2-private-escrow-evidence.mjs';
import {inspectM2PublicSourceObservations} from '@/lib/m2-public-source-evidence.mjs';
import {inspectM2FirstPrivateEvaluation} from '@/lib/m2-first-eval-evidence.mjs';
import recordedEvidence from '../../../../../../docs/M2_STORED_TRAIN_REPLAY_EVIDENCE.json';
import openFootballEvidence from '../../../../../../docs/M2_OPENFOOTBALL_TRAIN_REPLAY_EVIDENCE.json';
import privateEscrowEvidence from '../../../../../../docs/M2_OPENFOOTBALL_PRIVATE_ESCROW_EVIDENCE.json';
import publicSourceEvidence from '../../../../../../docs/M2_PUBLIC_SOURCE_OBSERVATION_EVIDENCE.json';
import firstScoreEvidence from '../../../../../../docs/M2_FIRST_PRIVATE_EVALUATION_EVIDENCE.json';
import m3HistoricalArchive from '../../../../../../docs/M2_PRIVATE_RPL_HISTORY_EVIDENCE.json';
import m3PublicCc0Shape from '../../../../../../docs/M2_CC0_RPL_DEVELOPMENT_SOURCE_SHAPE_EVIDENCE.json';
import m3PublicAnomalies from '../../../../../../docs/M2_CC0_RPL_ANOMALY_CORROBORATION_EVIDENCE.json';
import m3PrivateReadOnlyEvidence from '../../../../../../docs/M3_PRIVATE_HISTORY_DATE_TRIAGE_EVIDENCE.json';
import m3PublicRosters from '../../../../../../docs/M3_PUBLIC_SEVEN_SEASON_CLUB_ROSTERS_EVIDENCE.json';
import m3SignatureEvidence from '../../../../../../docs/M3_SEVEN_SEASON_MEMBERSHIP_SIGNATURE_EVIDENCE.json';
import m3CalendarEvidence from '../../../../../../docs/M3_PRIVATE_CALENDAR_MASK_TRIAGE_EVIDENCE.json';
import m3GraphEvidence from '../../../../../../docs/M3_SCORE_FREE_FIXTURE_GRAPH_EVIDENCE.json';
import m3MinuteEvidence from '../../../../../../docs/M3_FIVE_CC0_UTC_MINUTE_HISTOGRAM_EVIDENCE.json';
import m3SixRfsAnchors from '../../../../../../docs/M3_TWO_SEASON_SIX_RFS_ANCHORS_EVIDENCE.json';
import {inspectM3SourceCrosschecks} from '@/lib/m3-source-crosschecks.mjs';
import {inspectM3Topology} from '@/lib/m3-source-topology-evidence.mjs';
import {inspectM3SourceRights} from '@/lib/m3-source-rights.mjs';
import m3RightsEvidence from '../../../../../../docs/M3_A3_SOURCE_RIGHTS_READINESS_EVIDENCE.json';
import {inspectM3MissingCc0PublicTotals} from '@/lib/m3-public-missing-seasons.mjs';
import m3MissingCc0Evidence from '../../../../../../docs/M3_TWO_MISSING_CC0_SEASONS_PUBLIC_TOTALS_EVIDENCE.json';
import m3A3Evidence from '../../../../../../docs/M3_A3_SEVEN_SEASON_RETROSPECTIVE_READINESS_2026-11-11.json';
import m3DevelopmentEvidence from '../../../../../../docs/M3_A4_A5_A6_REAL_DEVELOPMENT_2026-11-11.json';
import {inspectM3OwnerDevelopment} from '@/lib/m3-owner-development.mjs';
import {M3DevelopmentWorkbench} from '@/components/m3-development-workbench';

export const dynamic='force-dynamic';

export default async function Page(){
  // Authorize before inspecting any further state; redirect is fail-closed.
  await requireOwner();
  const m3Development=inspectM3OwnerDevelopment(m3A3Evidence,m3DevelopmentEvidence);
  const m3Rights=inspectM3SourceRights(m3RightsEvidence);
  const m3MissingCc0=inspectM3MissingCc0PublicTotals(m3MissingCc0Evidence);
  const m3References=m3PublicCc0Shape.developmentSeasonsObserved;
  const m3Archive=m3HistoricalArchive.databaseVerification;
  const m3Triage=m3PrivateReadOnlyEvidence.independentPublicAndPrivateStructuralCrosschecks;
  const m3TriageLimits=m3PrivateReadOnlyEvidence.limitations;
  const m3Topology=inspectM3Topology(m3PublicRosters,m3SignatureEvidence,m3CalendarEvidence,
    m3PrivateReadOnlyEvidence);
  const m3Crosschecks=inspectM3SourceCrosschecks(m3GraphEvidence,m3MinuteEvidence,
    m3SixRfsAnchors);
  const m3EvidenceConsistent=m3Topology.state==='corroborated' &&
    m3Archive.matchCount===1680 &&
    m3Archive.snapshotCount===7 && m3Archive.sealedHoldoutRead===false &&
    m3HistoricalArchive.run.importReceipt.sourceOnly===true &&
    m3HistoricalArchive.run.importReceipt.modelTrainingApproved===false &&
    m3References.length===5 &&
    m3References.reduce((total,item)=>total+item.structuralMatchRows,0)===1200 &&
    m3PublicAnomalies.awarded.independentlyCorroboratedAsNotPlayed===6 &&
    m3PrivateReadOnlyEvidence.totalSourceFinishedRecords===1680 &&
    m3PrivateReadOnlyEvidence.queryType==='READ_ONLY_SELECT_EXISTING_FF_PRIVATE_DEVELOPMENT_TABLES' &&
    m3Triage.sixTechnicalAwardExactDaysAndScoreDirectionsUnique===true &&
    m3Triage.samePrivateHomeClubOnBoth2020OrenburgAwardDates===true &&
    m3Triage.samePrivateAwayClubOnBoth2020SochiAwardDates===true &&
    m3Triage.samePrivateRotorClubAsHomeAndAwayAcrossTwo2020AwardDates===true &&
    m3Triage.officialResultRevision2022_23.privateDayCount0_3===1 &&
    m3Triage.officialResultRevision2022_23.privateDayCount1_1===0 &&
    m3Triage.season2023_24OfficialHomeAwaySwap.matchingPrivateReversedClubIdPairs===1 &&
    m3TriageLimits.independentPrivateProviderIdToOfficialClubCrosswalkAccepted===false &&
    m3TriageLimits.technicalDayPatternPromotedToConfirmedPlayedGoalClassification===false &&
    m3TriageLimits.sealedHoldout2025_26Read===false &&
    m3TriageLimits.protectedRealModelTrainingAuthorized===false;
  const evidence=summarizeM2OwnerEvidence(recordedEvidence);
  const openFootballReplay=inspectM2OpenFootballReplay(openFootballEvidence);
  const privateEscrow=inspectM2ProtectedPrivateEscrow(privateEscrowEvidence,openFootballEvidence);
  const sourceObservation=inspectM2PublicSourceObservations(publicSourceEvidence);
  const firstEvaluation=inspectM2FirstPrivateEvaluation(firstScoreEvidence);
  const [latest,publicSources,openFootball]=await Promise.all([
    readM2TrainOnlyRun(),readM2PublicSourcesRun(),readM2OpenFootballTrainRun()
  ]);
  return <>
    <PageHeading eyebrow="OWNER · M2 / M3 / M4" title="Контроль исследования"
      subtitle="Защищённый, только для чтения: первое измерение 2025/26, происхождение данных и ограничения после принятия M2 владельцем. M3 принят 8/8; M4 открыт; первая предварительная оценка R15 выполнена. Публикация прогнозов запрещена."/>
    <div className="stat-grid">
      <div className="stat"><span>Общий этап M2</span><strong>8/8</strong>
        <small>Два полных аудита приняты владельцем 09.11.2026; M3 принят 11.11.2026.</small></div>
      <div className="stat"><span>Этап M3 · ретроспективное исследование</span>
        <strong>{m3Development.state==='verified_retrospective'?'8/8':'—'}</strong>
        <small>A1–A8 приняты 11.11.2026. M4 выполняется отдельно; публичных прогнозов нет.</small></div>
      <div className="stat"><span>Вход владельца · GitHub OAuth</span><strong>Принят</strong>
        <small>Реальный вход и анонимный отказ подтверждены 05.11.2026; вход под чужим GitHub не проверялся в браузере.</small></div>
      <div className="stat"><span>Архивные train-only запуски v1</span>
        <strong>{evidence.state==='recorded'?'2/2':'—'}</strong>
        <small>Записанное наблюдение, не утверждённая модель</small></div>
      <div className="stat"><span>Коэффициенты OpenFootball · закрытый escrow</span>
        <strong>{privateEscrow.state==='recorded'?'1/1':'—'}</strong>
        <small>Реальное хранение TRAIN_ONLY_UNAPPROVED, не model lock.</small></div>
      <div className="stat"><span>Старый протокол Footbolno v1</span><strong>архив</strong>
        <small>Не блокирует новый независимый путь OpenFootball.</small></div>
      <div className="stat"><span>Оценка 2025/26</span>
        <strong>{firstEvaluation.state==='recorded'?'1/1':'—'}</strong>
        <small>{firstEvaluation.state==='recorded'?'182/240 матчей, 58 отказов; метрики приватные':
          'Подтверждение первого теста не прошло проверку SHA'}</small></div>
    </div>
    <p className="source-lab-note"><a href="/admin/prospective">M4 · Прогнозные циклы и предварительная оценка R15 ↗</a></p>
    <M3DevelopmentWorkbench summary={m3Development}/>
    <details className="panel informative">
      <summary>Архив диагностики M3 · состояние до 11.11.2026</summary>
      <p className="source-lab-note">Ниже — исторические промежуточные результаты 09–10.11.
        Утверждения «0 подтверждённых» и «A3 открыто» относятся только к тому
        моменту и заменены текущим исследовательским свидетельством выше.</p>
    <section className="panel informative">
      <h2>M3 · Семилетний архив · проверка пригодности данных</h2>
      <p className="source-lab-note">Лицензирование исторических данных:
        {m3Rights.state==='recorded_unapproved'?
          <> <strong>RIGHTS_UNVERIFIED</strong> для {m3Rights.seasons.length}/7 сезонов,
            подтверждённых для обучения строк <strong>{m3Rights.eligibleRowsAttested}</strong>.
            Условия OpenFoot разрешают внутреннее обучение на правомерно полученных данных,
            но лицензии конкретного исходного RPL-потока не установлены.
            RSSSF используется только как справочный источник, а не как готовый CC0-архив.</>:
          <> <strong>Недействительное свидетельство</strong>: источник и права не подтверждены,
            исследовательская подготовка заблокирована.</>}
        {' '}Никаких приватных выборок, автоматического импорта или обучения.
      </p>
      <div className="source-lab-note">
        <strong>Проверка двух отсутствующих сезонов CC0:</strong>{' '}
        {m3MissingCc0.state==='public_aggregate_concordance_unapproved'?
          <>совпадение общих сумм голов {m3MissingCc0.publicTotalsAgreementCount}/2
            (2021/22: 639, 2022/23: 730) между ранее сохранённым
            Footbolno и ретроспективными таблицами RSSSF.
            Проверена только публичная сумма; <strong>отдельных матчей не проверено</strong>.
            Результат 2022/23 включает административную коррекцию 1:1 → 0:3.
            Footbolno публикует по CC BY 4.0 с <a
              href="https://footbolno.ru/otkrytye-dannye" target="_blank"
              rel="noopener noreferrer">обязательной атрибуцией</a>.
            Это не разрешение на обучение из приватного OpenFoot.</>:
          <>свидетельство недействительно: сопоставление публичных сумм отклонено.</>}
      </div>
      {m3EvidenceConsistent?<div>
        <p><strong>1 680</strong> приватных записей источника за 2018/19–2024/25,
          но <strong>0 независимо подтверждённых пригодных строк</strong> для нового обучения.
          Это отсутствие подтверждения, а не отсутствие сыгранных матчей.
          M3-A3 остаётся открытым.</p>
        <div className="source-lab-table-wrapper"><table className="source-lab-table">
          <caption className="source-lab-note">Отдельный публичный CC0-архив не сопоставлен с приватным источником</caption>
          <thead><tr><th scope="col">Сезон</th><th scope="col">Приватный источник</th>
            <th scope="col">Публичный CC0</th><th scope="col">Ограничения</th></tr></thead>
          <tbody>{m3Archive.seasons.map(season=>{
            const reference=m3References.find(item=>item.season===season);
            return <tr key={season}>
              <th scope="row">{season}</th><td>240 записей · не одобрены</td>
              <td>{reference?reference.structuralMatchRows:'Нет в проверенных CC0-путях'}</td>
              <td>{reference?
                `Технических исходов: ${reference.explicitAwardedStatusRows===null?'не классифицированы':reference.explicitAwardedStatusRows}; без часа в строке: ${reference.rowsWithoutExplicitClockTime}`:
                season==='2022/23'?'RSSSF: известен пересмотр итогового результата':
                'RSSSF: ретроспективный источник; сопоставление не выполнено'}
                {season==='2023/24'?'; ошибка направления хозяев поля':''}</td>
            </tr>;
          })}</tbody>
        </table></div>
        {m3Crosschecks.state==='corroborated'?<div>
          <h3>M3-A3 · Новые независимые сопоставления источников</h3>
          <div className="stat-grid">
            <div className="stat"><span>Структурные соответствия матчей · пять сезонов</span>
              <strong>{m3Crosschecks.structurallyLinked}/1200</strong>
              <small>Дата, направление и анонимные профили; не подтверждение сыгранных голов.</small></div>
            <div className="stat"><span>Совпадения UTC-минут · только распределения</span>
              <strong>{m3Crosschecks.anonymousMinuteOverlaps}/{m3Crosschecks.publicClocked}</strong>
              <small>Совпадения минутных корзин, не установленные пары отдельных матчей.</small></div>
            <div className="stat"><span>Отсутствующий час в открытом источнике</span>
              <strong>{m3Crosschecks.missingPublicClocks}</strong>
              <small>Не заменён выдуманным временем 00:00.</small></div>
            <div className="stat"><span>Примеры РФС · два сезона без CC0</span>
              <strong>{m3Crosschecks.officialSpotAnchors}/6</strong>
              <small>Проверки ретроспективных минут и итоговых результатов, не 480 матчей.</small></div>
            <div className="stat"><span>Допуск приватных записей к обучению</span>
              <strong>{m3Crosschecks.independentlyEligiblePrivateRows}</strong>
              <small>M3-A3 остаётся открытым. Недостаточно подтверждений, не отсутствие матчей.</small></div>
          </div>
          <p className="source-lab-warning">Совпадение источников не удостоверяет
            оригинальное историческое время публикации и начала матча, права
            приватного провайдера, юридическую идентичность клубов или голы на поле.
            Из шести проверочных матчей один имеет поздний технический результат
            0:3 вместо сыгранных 1:1. Данные 2025/26 не открывались; никакая
            реальная модель не переобучалась.</p>
          <p><a className="sources-method"
            href="https://github.com/StanleyLl0yd/FootballForecast/blob/main/docs/M3_SCORE_FREE_FIXTURE_GRAPH_REPRODUCTION_2026-11-10.md"
            target="_blank" rel="noopener noreferrer">Граф соответствий ↗</a>
            {' '}<a className="sources-method"
            href="https://github.com/StanleyLl0yd/FootballForecast/blob/main/docs/M3_FIVE_CC0_UTC_MINUTE_HISTOGRAM_REPRODUCTION_2026-11-10.md"
            target="_blank" rel="noopener noreferrer">Временные корзины ↗</a>
            {' '}<a className="sources-method"
            href="https://github.com/StanleyLl0yd/FootballForecast/blob/main/docs/M3_TWO_SEASON_SIX_RFS_ANCHORS_REPRODUCTION_2026-11-10.md"
            target="_blank" rel="noopener noreferrer">Шесть сверок РФС ↗</a></p>
        </div>:<p role="alert" className="source-lab-error">Новые агрегированные
          подтверждения не прошли проверку целостности. Нельзя считать
          исторические матчи или UTC-время подтверждёнными.</p>}
        <h3>Проверка с живой базой · кандидаты на ручное подтверждение</h3>
        <div className="stat-grid">
          <div className="stat"><span>Технические результаты · совпадение даты и счёта</span>
            <strong>6</strong><small>Шесть уникальных кандидатов. Клубные ID не аттестованы.</small></div>
          <div className="stat"><span>Матч с пересмотренным результатом · 2022/23</span>
            <strong>1</strong><small>На поле 1:1; в архиве на эту дату имеется 0:3, но нет 1:1.</small></div>
          <div className="stat"><span>Обмен полем · 2023/24</span>
            <strong>2</strong><small>Два счёта 1:0 и обратный порядок клубных ID; связывание с названиями ожидает проверки.</small></div>
          <div className="stat"><span>Профили участия клубов · семь сезонов</span>
            <strong>{m3Topology.verifiedProfileGroups}/16</strong>
            <small>Совпадение всех групп: 12 одиночных профилей, 14 клубов в неоднозначных группах. Соответствия ID и названий не доказаны.</small></div>
          <div className="stat"><span>Даты и анонимные профили · без счёта матчей</span>
            <strong>{m3Topology.calendarDayCandidates}/8</strong>
            <small>«Оренбург», «Сочи», «Ротор» и два публичных события «Сочи» – «Спартак». Календарь UTC и клубные ID не аттестованы.</small></div>
        </div>
        <p className="source-lab-note">Это только агрегатная проверка приватной базы PostgreSQL 17:
          технические даты и счета уникальны, повторяющиеся клубные ID согласуются
          с тремя парами публичных матчей. Исходные ID, строки и параметры модели не раскрываются.
          Никакие записи не удалены, исправлены или допущены к обучению.</p>
        <p><a className="sources-method"
          href="https://github.com/StanleyLl0yd/FootballForecast/blob/main/docs/M3_PRIVATE_HISTORY_DATE_TRIAGE_EVIDENCE.json"
          target="_blank" rel="noopener noreferrer">Проверить агрегированное свидетельство ↗</a></p>
        <p><a className="sources-method"
          href="https://github.com/StanleyLl0yd/FootballForecast/blob/main/docs/M3_CALENDAR_MASK_CROSSCHECK_2026-11-09.md"
          target="_blank" rel="noopener noreferrer">Проверка семисезонных профилей и дат ↗</a></p>
        <p className="source-lab-warning">В независимых публичных архивах установлены шесть
          технических результатов и ошибка «хозяева/гости» 2023/24. Их нельзя
          автоматически вычитать из 1 680 приватных строк без сопоставления матчей.
          Клубная идентичность, сыгранные голы и историческое UTC/as-of не подтверждены.
          Повторное использование 2025/26 запрещено. Реальное обучение M3 пока заблокировано.</p>
        <p><a className="sources-method"
          href="https://github.com/StanleyLl0yd/FootballForecast/blob/main/docs/M3_SOURCE_READINESS_2026-11-09.md"
          target="_blank" rel="noopener noreferrer">Отчёт M3-A3 ↗</a>
          {' '}<a className="sources-method" href="https://github.com/StanleyLl0yd/FootballForecast/issues/271"
          target="_blank" rel="noopener noreferrer">Критерии M3 #271 ↗</a></p>
      </div>:<p role="alert" className="source-lab-error">
        Агрегированные свидетельства не прошли проверку согласованности.
        Нельзя считать историю РПЛ пригодной для обучения.</p>}
    </section>
    </details>
    <section className="panel informative">
      <h2>Контроль M2 · принятое и оставшиеся ограничения</h2>
      <div className="source-lab-table-wrapper"><table className="source-lab-table">
        <caption className="source-lab-note">Статусы относятся к текущему сохранённому наблюдению; ни один не предоставляет разрешений</caption>
        <thead><tr><th scope="col">Этап</th><th scope="col">Состояние</th><th scope="col">Следующее доказательство</th></tr></thead>
        <tbody>
          <tr><th scope="row">Веб-интерфейс владельца</th><td>Принят 05.11.2026</td>
            <td>Вход владельца и перенаправление без сессии проверены в браузере; чужой GitHub-аккаунт проверен только модульными тестами.</td></tr>
          <tr><th scope="row">Воспроизводимость train-only</th>
            <td>{evidence.state==='recorded'?'Два запуска записаны':'Не удалось проверить evidence'}</td>
            <td>Сопоставление исходных job logs и SHA; без статуса утверждённой модели</td></tr>
          <tr><th scope="row">Новый источник обучения</th><td>OpenFootball CC0</td>
            <td>Закреплённый Git blob 2024/25: 240 матчей, 16 клубов. Новый протокол календарных дат; training-only не означает одобрение модели.</td></tr>
          <tr><th scope="row">Первое измерение 2025/26</th>
            <td>{firstEvaluation.state==='recorded'?'Приватно сохранено 09.11.2026':'Подтверждение недостоверно'}</td>
            <td>Football-Data Russia: 240 завершённых матчей, 182 оценки и 58 отказов. DAY_ONLY, не аутентифицированный pre-match/as-of.</td></tr>
          <tr><th scope="row">Неизменяемая заявка до открытия результатов</th>
            <td>{firstEvaluation.state==='recorded'?'1/1 · использована':'Нет проверенного подтверждения'}</td>
            <td>До первого чтения были закреплены URL источника, SHA кода и модели, правила выбора матчей. SHA полученного CSV и выборки зафиксированы после чтения; повторный запуск запрещён.</td></tr>
          <tr><th scope="row">Аудиты репозитория и приёмка владельцем</th><td>Приняты 09.11.2026</td>
            <td>Два полных прохода и проверка CI/Security/CodeQL/browser, Vercel и Supabase. Остаточные риски приняты, но не устранены; M3 открыт отдельно.</td></tr>
        </tbody>
      </table></div>
      <p className="source-lab-warning">Первый защищённый тест завершён, но модель не утверждена для production.
        Дата без подтверждённого UTC-часа не доказывает историческую as-of доступность. Не заявляем
        превосходство над букмекерами и не переоцениваем тот же контрольный сезон.</p>
    </section>
    <section className="panel informative">
      <h2>Закрытое хранение настоящей модели · 2024/25</h2>
      {privateEscrow.state==='recorded'?<div>
        <p>Подтверждена <strong>одна сохранённая модель Poisson</strong> на OpenFootball CC0:
          {' '}{privateEscrow.trainingMatches} матчей, {privateEscrow.trainingClubs} клубов.
          Канонические коэффициенты размером {privateEscrow.modelBytes} байт
          находятся только в закрытой append-only таблице Supabase Frankfurt с RLS.</p>
        <p>SHA-256 приватного артефакта: <code>{privateEscrow.artifactSha256}</code>.
          {' '}Отпечаток fitted-модели: <code>{privateEscrow.fittedModelSha256}</code>.</p>
        <p>Подтверждающий защищённый запуск:
          {' '}<a className="sources-method"
            href={`https://github.com/StanleyLl0yd/FootballForecast/actions/runs/${privateEscrow.runId}`}
            target="_blank" rel="noopener noreferrer">#{privateEscrow.runId} ↗</a>;
          {' '}Git SHA: <code>{privateEscrow.codeSha}</code>.</p>
        <p className="source-lab-warning">Обученная модель по-прежнему имеет статус
          TRAIN_ONLY_UNAPPROVED для production. Независимый приватный тест 2025/26
          выполнен один раз без повторного обучения; публичные прогнозы запрещены.</p>
      </div>:<p role="alert" className="source-lab-error">
        Закреплённое evidence закрытого escrow не прошло проверку.
        Нельзя утверждать наличие верифицированной модели.</p>}
    </section>
    <section className="panel informative">
      <h2>Первое фиксированное измерение · РПЛ 2025/26</h2>
      {firstEvaluation.state==='recorded'?<div>
        <p><strong>182/240</strong> матчей оценены ранее обученной моделью Poisson;
          <strong> 58</strong> матчей с «Балтикой» или «Сочи» исключены по
          заранее заданному правилу. Численные Log Loss, Brier, RPS и точность 1X2
          находятся только в закрытой таблице Supabase, без исходных матчей и коэффициентов на сайте.</p>
        <p>Однократная заявка и результат:
          <strong> 1/1</strong>. Исследование: <code>{firstEvaluation.studyId}</code>.
          Защищённый GitHub Actions:
          {' '}<a className="sources-method"
            href={`https://github.com/StanleyLl0yd/FootballForecast/actions/runs/${firstEvaluation.runId}`}
            target="_blank" rel="noopener noreferrer">запуск #42590191735 ↗</a>.</p>
        <p>SHA-256 исходного ответа: <code>{firstEvaluation.sourceSha256}</code>.
          {' '}Выбранные строки: <code>{firstEvaluation.cohortSha256}</code>.
          {' '}Контрольное подтверждение: <code>{firstEvaluation.receiptSha256}</code>.</p>
        <p className="source-lab-warning">Исходный CSV не сохранён целиком в неизменяемом архиве:
          полное побайтовое повторение расчёта сейчас не гарантировано. Это
          <strong> DAY_ONLY / NON_STRICT_RETROSPECTIVE</strong>, не прогноз с подтверждённым временем начала.
          Нельзя подбирать параметры или повторно использовать 2025/26 для выбора модели.
          M3 открыт только для отдельной разработки; повторная оценка 2025/26 и публикация прогнозов запрещены.</p>
      </div>:<p role="alert" className="source-lab-error">
        Публичное подтверждение первого исследования не прошло проверку.
        Сверьте приватную таблицу и исходный защищённый GitHub workflow;
        не показывайте неподтверждённые результаты.</p>}
    </section>
    <div className="panel-grid secondary-panels">
      <section className="panel informative">
        <h2>Закреплённые идентификаторы</h2>
        {evidence.receipt?<div>
          <p>Источник CSV: <code>{evidence.receipt.sourceSha256}</code></p>
          <p>Временная модель: <code>{evidence.receipt.fittedModelSha256}</code></p>
          <p>Обучающие строки: <code>{evidence.receipt.trainRowsSha256}</code></p>
          <p>Git SHA задания: <code>{evidence.receipt.codeSha}</code></p>
          <p>SHA-256 JSON: <code>{evidence.receipt.receiptSha256}</code></p>
          <p>Исходные задания: {evidence.runs.map(id=><span key={id}>
            <a className="sources-method" href={`https://github.com/StanleyLl0yd/FootballForecast/actions/runs/${id}`}
              target="_blank" rel="noopener noreferrer">#{id} ↗</a>{' '}</span>)}</p>
        </div>:<p role="alert" className="source-lab-error">
          Evidence не прошло закрытую проверку. Не используйте его для допуска.</p>}
      </section>
      <section className="panel informative">
        <h2>Последний ручной GitHub workflow</h2>
        {latest.state==='run'?<p>Статус: <strong>{latest.status}</strong>
          {latest.conclusion?` · ${latest.conclusion}`:''}.
          {' '}<a href={latest.url} target="_blank" rel="noopener noreferrer">
            Запуск #{latest.id} ↗</a>. Git SHA: <code>{latest.sha}</code>.
          Это только публичные метаданные запуска, а не attest/approval.</p>:
          <p>{latest.state==='no_runs'?'Публичных запусков нет.':
            'Публичный GitHub API недоступен либо не подтвердил последний запуск.'}</p>}
        <p><a className="sources-method"
          href="https://github.com/StanleyLl0yd/FootballForecast/actions/workflows/m2-manual-research-lock.yml"
          target="_blank" rel="noopener noreferrer">Проверить защищённый workflow ↗</a></p>
        <p><a className="sources-method"
          href="https://github.com/StanleyLl0yd/FootballForecast/issues/182"
          target="_blank" rel="noopener noreferrer">Условия приёмки #182 ↗</a></p>
        <h3>Новый OpenFootball-only train-only</h3>
        {openFootballReplay.state==='recorded'?<p>Два защищённых независимых
          train-only запуска: <strong>2/2 воспроизводимы</strong>. Контроль:
          <strong> {openFootballReplay.receipt.trainingMatches} матчей,
          {' '}{openFootballReplay.receipt.trainingClubs} клубов</strong>;
          {' '}исходы {openFootballReplay.receipt.homeWins}/
          {openFootballReplay.receipt.draws}/{openFootballReplay.receipt.awayWins}.
          <span className="source-lab-note"> Модель:
            <code>{openFootballReplay.receipt.fittedModelSha256}</code>.
            {' '}Источник: <code>{openFootballReplay.receipt.sourceSha256}</code>.
            {' '}Только TRAIN_ONLY_UNAPPROVED, не утверждённая модель.</span>
          {openFootballReplay.runs.map((id:number)=><a className="sources-method" key={id}
            href={`https://github.com/StanleyLl0yd/FootballForecast/actions/runs/${id}`}
            target="_blank" rel="noopener noreferrer">Исходный запуск #{id} ↗ </a>)}
        </p>:<p role="alert">Закреплённые данные OpenFootball train-only не прошли проверку
          SHA: результат не одобрен.</p>}
        {openFootball.state==='run'?<p>Исследовательский запуск:
          {' '}<strong>{openFootball.status}</strong>
          {openFootball.conclusion?` · ${openFootball.conclusion}`:''}.
          {' '}<a href={openFootball.url} target="_blank" rel="noopener noreferrer">
            #{openFootball.id} ↗</a>. Git SHA: <code>{openFootball.sha}</code>.</p>:
          <p>{openFootball.state==='no_runs'?'Новый учебный запуск ещё не производился.':
            'Метаданные новой исследовательской задачи недоступны.'}</p>}
        <p><a className="sources-method"
          href="https://github.com/StanleyLl0yd/FootballForecast/actions/workflows/m2-openfootball-train-only.yml"
          target="_blank" rel="noopener noreferrer">OpenFootball train-only · CC0 ↗</a></p>
        <p className="source-lab-note">Новый протокол «m2-openfootball-calendar-v1» не зависит от Footbolno:
          исходный train-only запуск без БД проверяет воспроизводимость, а отдельный owner-only
          escrow сохраняет реальные коэффициенты в защищённой таблице.
          Ни один из них не читает 2025/26 и не публикует модель или прогнозы.</p>
        <h3>Независимые публичные источники</h3>
        <p>Позднее независимое структурное наблюдение OpenFoot Starter:
          <strong> 240/240 матчей, 16 клубов</strong> (104 завершены, 136 запланированы),
          240 полей UTC. {' '}<a className="sources-method"
            href="https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41632612945"
            target="_blank" rel="noopener noreferrer">Защищённый запуск #41632612945 ↗</a>.
          Каталог поставщика <a className="sources-method"
            href="https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41635173009"
            target="_blank" rel="noopener noreferrer">#41635173009 ↗</a> назвал
          первоисточником FotMob с заявленной лицензией «Unlicensed-Beta».
          <strong> Автоматический производственный импорт не разрешён.</strong>
          Полнота структуры не удостоверяет право повторного использования или точность фактов.</p>
        <h3>Первое публичное демо · историческое наблюдение 03.11.2026</h3>
        {sourceObservation.state==='recorded'?<div>
          <p>Первичный журнал:
            {' '}<a className="sources-method"
              href={`https://github.com/StanleyLl0yd/FootballForecast/actions/runs/${sourceObservation.runId}`}
              target="_blank" rel="noopener noreferrer">запуск #{sourceObservation.runId} ↗</a>.
            Результаты источников не означают допуск к обучению или публикации.</p>
          <div className="source-lab-table-wrapper"><table className="source-lab-table">
            <caption className="source-lab-note">Только агрегаты одного защищённого наблюдения, не данные матчей и не утверждённые источники</caption>
            <thead><tr><th scope="col">Источник</th><th scope="col">Наблюдение</th>
              <th scope="col">Ограничение</th></tr></thead>
            <tbody>
              <tr><th scope="row">OpenFootball · 2024/25</th>
                <td>{sourceObservation.openFootball.matches} матчей, {sourceObservation.openFootball.clubs} клубов</td>
                <td>Закреплённый исторический набор; время начала матчей не проверено.</td></tr>
              <tr><th scope="row">OpenFoot · 2026/27</th>
                <td>{sourceObservation.openFoot.matches} матчей, {sourceObservation.openFoot.clubs} клубов</td>
                <td>Первое демо: PARTIAL_UNAPPROVED (5 матчей). Более поздняя отдельная проверка дала 240/240, но права FotMob не утверждены.</td></tr>
              <tr><th scope="row">SportScore · 03.11.2026</th>
                <td>{sourceObservation.sportScore.matches} подтверждённых наблюдений</td>
                <td>Один UTC-день, не доказательство отсутствия матчей или полного календаря.</td></tr>
            </tbody>
          </table></div>
          <p className="source-lab-note">Контроль ответов:
            OpenFoot <code>{sourceObservation.openFoot.responseSha256}</code>;
            SportScore <code>{sourceObservation.sportScore.responseSha256}</code>.
            Исходные строки и приватные данные не сохраняются на этой странице.</p>
        </div>:<p role="alert" className="source-lab-error">
          Историческое наблюдение источников не прошло закрытую проверку;
          не используйте его для приёмки.</p>}

        {publicSources.state==='run'?<p>Последний диагностический запуск:
          {' '}<strong>{publicSources.status}</strong>
          {publicSources.conclusion?` · ${publicSources.conclusion}`:''}.
          {' '}<a href={publicSources.url} target="_blank" rel="noopener noreferrer">
            #{publicSources.id} ↗</a>. Git SHA: <code>{publicSources.sha}</code>.</p>:
          <p>{publicSources.state==='no_runs'?'Диагностических запусков нет.':
            'Метаданные диагностического workflow недоступны.'}</p>}
        <p><a className="sources-method"
          href="https://github.com/StanleyLl0yd/FootballForecast/actions/workflows/m2-public-sources-observe.yml"
          target="_blank" rel="noopener noreferrer">Проверить OpenFootball / SportScore / OpenFoot demo ↗</a></p>
        <p className="source-lab-note">Успех workflow подтверждает выполнение заданий, но не доступность,
          полноту или достоверность данных обоих источников. Реальные ответы проверяются отдельно в summary.
          Ни одна диагностика не утверждает model lock и не открывает holdout.</p>
        <p className="source-lab-note">Здесь нет управляющих кнопок, API записи, экспорта приватных строк
          или операций с Supabase.</p>
      </section>
    </div>
    <M2CandidateReplay/>
    <ResearchLockViewer/>
    <M2AnchorRequestViewer/>
  </>;
}
