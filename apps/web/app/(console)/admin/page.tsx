import {requireOwner} from '@/lib/auth';
import {readOverdueScheduledCount} from '@/lib/current-freshness';
import {PageHeading} from '@/components/empty-state';
import {OwnerWindowRefresh} from '@/components/owner-window-refresh';
import {ownerWindowRefreshEnabled} from '@/lib/window-owner-dispatch';

export const dynamic = 'force-dynamic';

export default async function Page(){
  await requireOwner();
  const freshness=await readOverdueScheduledCount();
  const status=freshness.state==='ready'
    ? freshness.count>0
      ? `Матчей со статусом «запланирован», начавшихся более двух часов назад: ${freshness.count}. Итоги не подтверждены в базе.`
      : 'Просроченных статусов по двухчасовому порогу не обнаружено.'
    : freshness.state==='not_configured'
      ? 'Публичное чтение Supabase не настроено; актуальность матчей не определена.'
      : 'Не удалось проверить актуальность статусов матчей.';
  return <>
    <PageHeading eyebrow="ADMIN" title="Администрирование" subtitle="Административный раздел доступен только владельцу."/>
    <section className="panel informative">
      <h2>Текущий этап: M4 · 5/8 · Закрытое прогнозирование</h2>
      <h3>M1: защищённая проверка данных</h3>
      <p>Защищённый импорт Footbolno и сверка источников выполняются отдельно через GitHub Actions. Из веб-интерфейса нельзя запускать импорт, обучать модели или изменять источники. Прогнозы ещё не опубликованы. M2 принят 09.11.2026 после двух полных аудитов с явно сохранёнными научными ограничениями. Единственная приватная ретроспективная оценка фиксированной модели выполнена (182/240, 58 отказов), но публикация прогнозов не разрешена; M3 принят 11.11.2026 как закрытое ретроспективное исследование; M4 отдельно открыт для будущих приватных shadow-прогнозов без разрешения на публикацию. Приватные метрики не раскрываются. Статус и локальный просмотр агрегатного аттестата доступны в защищённом разделе исследований.</p>
      <p><a className="sources-method" href="/admin/research">Защищённые M2 / M3 / M4: доказательства и ограничения ↗</a></p>
      <p><a className="sources-method" href="/admin/prospective">M4: приватный проспективный контроль ↗</a></p>
      <p><a className="sources-method" href="/admin/analytics">Приватный кабинет прогнозов и метрик ↗</a></p>
      <h3>Обновление ближайшего тура</h3>
      {ownerWindowRefreshEnabled(process.env)
        ? <OwnerWindowRefresh/>
        : <p>Ручной запуск пока не активирован.</p>}
      <h3>Справочные и технические страницы</h3>
      <p><a className="sources-method" href="/data">Реестр источников ↗</a></p>
      <p><a className="sources-method" href="/archive">Публичный архив ↗</a></p>
      <p><a className="sources-method" href="/connectivity">Проверка связи ↗</a></p>
      <p><a className="sources-method" href="/matches">Публичный каталог матчей ↗</a></p>
      <h3>Актуальность результатов РПЛ</h3>
      <p>{status}</p>
      <p>Это только сигнал задержки источника после запланированного начала, а не подтверждение завершения матча. Записи и результаты автоматически не исправляются.</p>
    </section>
  </>;
}
