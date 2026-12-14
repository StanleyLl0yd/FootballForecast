import {EmptyState,PageHeading} from '@/components/empty-state';
import {CalendarDays,ChartNoAxesCombined,Database,FlaskConical} from 'lucide-react';
import {readPublicOverview} from '@/lib/public-overview';
import {readLatestCatalogUpdate,readOverdueScheduledCount} from '@/lib/current-freshness';
import Link from 'next/link';
import {ownerAccess} from '@/lib/auth';
import {readOwnerAnalytics} from '@/lib/owner-analytics';
import {OwnerHome} from '@/components/owner-home';
export const dynamic='force-dynamic';
export const revalidate=0;
export default async function Dashboard(){
  let isOwner=false;
  try {isOwner=await ownerAccess();} catch { /* Fail closed. */ }
  if(isOwner){
    const owner=await readOwnerAnalytics({round:0,team:''});
    return <OwnerHome snapshot={owner.state==='ready'?owner.snapshot:null}/>;
  }
  const [data,latest,overdue]=await Promise.all([
    readPublicOverview(),readLatestCatalogUpdate(),readOverdueScheduledCount()
  ]);
  const lastChange=latest.updatedAt
    ?new Intl.DateTimeFormat('ru-RU',{dateStyle:'medium',timeStyle:'short',timeZone:'Europe/Moscow'}).format(new Date(latest.updatedAt))+' МСК'
    :'—';
  const connection=data.state==='ready'?'Публичная база подключена':
    data.state==='not_configured'?'Публичная база ещё не настроена':'Данные временно недоступны';
  return <><PageHeading eyebrow="ОБЗОР / РОССИЙСКАЯ ПРЕМЬЕР-ЛИГА" title="Футбольная аналитика" subtitle="Прогнозы и статистика с проверяемым происхождением данных. Время: Москва (МСК)."/><section className="panel informative"><h2>Личный кабинет</h2><p>Актуальный календарь, прогнозы и аналитика доступны владельцу после входа. <Link href="/login">Войти через GitHub</Link>.</p></section><div className="stat-grid"><div className="stat"><span>Матчей в базе</span><strong>{data.matches ?? "—"}</strong><small>{connection}</small></div><div className="stat"><span>Опубликованных прогнозов</span><strong>{data.forecasts ?? "—"}</strong><small>{data.state==="ready"?"Публичный архив":"Нет подтверждённых данных"}</small></div><div className="stat"><span>Log Loss</span><strong>—</strong><small>Частные исследовательские метрики не являются публичными прогнозами</small></div><div className="stat"><span>Последнее изменение записи</span><strong>{lastChange}</strong><small>Публичные матчи 2026/27 и далее; не время синхронизации</small></div></div><section className="panel informative"><h2>Актуальность каталога</h2>{overdue.state==='ready'?overdue.count>0?<p>Каталог отстаёт: у {overdue.count} матчей время начала прошло более двух часов назад, но статус остаётся «запланирован». Это не означает, что встречи не состоялись. <Link href="/matches">Матчи с неподтверждённым результатом</Link>.</p>:<p>Просроченных статусов не обнаружено; это не подтверждает полноту календаря.</p>:<p>Актуальность статусов проверить не удалось.</p>}<p>Публичный каталог не является обновляемой в реальном времени лентой результатов. Отсутствие ближайших матчей в базе не означает отсутствие матчей РПЛ.</p></section><div className="panel-grid"><section className="panel"><div className="panel-heading"><CalendarDays size={18}/><h2>Ближайшие матчи</h2></div>{data.fixtures.length ? <ul className="fixture-list">{data.fixtures.map(f=>
  <li key={f.id}><strong>{f.home} - {f.away}</strong>
  <span>{new Intl.DateTimeFormat('ru-RU',{dateStyle:'medium',timeStyle:'short',timeZone:'Europe/Moscow'}).format(new Date(f.kickoffAt))} МСК</span></li>
)}</ul> : <EmptyState
 title={data.state==='unavailable'?'Данные недоступны':
   data.state==='not_configured'?'Подключение данных не настроено':
   'Нет ближайших матчей с подтверждённым временем'}
 description={data.state==='unavailable'?
   'Не удалось получить сведения из публичной базы. Показатели не подменяются нулями.':
   data.state==='not_configured'?'Публичное подключение Supabase ещё не настроено.':
   'Исторические результаты уже доступны в разделе «Матчи». Проверьте актуальность публичного каталога. Встречи без подтверждённого часа начала не показываются как точное расписание.'} />}</section><section className="panel"><div className="panel-heading"><ChartNoAxesCombined size={18}/><h2>Вероятностная оценка</h2></div><EmptyState title="Нет проверенных прогнозов" description="Закрытые исследования и проспективные прогнозы выполняются отдельно. Публичные прогнозы не разрешены; превосходство над букмекерами не доказано." /></section></div><div className="panel-grid secondary-panels"><section className="panel informative"><div className="panel-heading"><Database size={18}/><h2>Покрытие данных</h2></div><p>Публичная витрина охватывает матчи сезонов 2024/25–2026/27. Отдельный закрытый исследовательский архив содержит семь сезонов РПЛ 2018/19–2024/25 (1 680 матчей). Наличие истории не означает проверенную точность прогнозов.</p><span className="status-chip">Публичный источник: Footbolno (CC BY 4.0)</span></section><section className="panel informative"><div className="panel-heading"><FlaskConical size={18}/><h2>Жизненный цикл моделей</h2></div><p>M0–M3 приняты; историческое исследование не доказывает строгую pre-match as-of точность. M4: зафиксированы реальные закрытые предматчевые прогнозы и завершена первая предварительная оценка. Фиксированная модель Пуассона не утверждена для production; четыре сравнения альтернатив выполнены в приватном исследовании без публикации результатов. Повторное использование контрольного сезона 2025/26 запрещено.</p><span className="status-chip">Текущий этап: M4 · 5/8 · закрытое прогнозирование</span></section></div><p className="source-disclaimer">Данные матчей: <a href="https://footbolno.ru/otkrytye-dannye" target="_blank" rel="noopener noreferrer">Footbolno (CC BY 4.0)</a>. Неизвестное точное время начала не заменяется фиктивным. Опубликованных прогнозов пока нет.</p></>}
