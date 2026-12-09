import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';

const read=path=>readFileSync(new URL(path,import.meta.url),'utf8');

test('public dashboard distinguishes current M4 and historical coverage from live data',()=>{
  const dashboard=read('../app/(console)/dashboard/page.tsx');
  assert.match(dashboard,/Текущий этап: M4 · 5\/8 · закрытое прогнозирование/);
  assert.doesNotMatch(dashboard,/Текущий этап: M[123]/);
  assert.match(dashboard,/семь сезонов РПЛ 2018\/19–2024\/25/);
  assert.match(dashboard,/Публичная витрина охватывает матчи/);
  assert.match(dashboard,/Повторное использование контрольного сезона 2025\/26 запрещено/);
  assert.match(dashboard,/Публичные прогнозы не разрешены/);
  assert.match(dashboard,/readLatestCatalogUpdate\(\)/);
  assert.match(dashboard,/readOverdueScheduledCount\(\)/);
  assert.match(dashboard,/не время синхронизации/);
  assert.match(dashboard,/Каталог отстаёт/);
  assert.match(dashboard,/Актуальность статусов проверить не удалось/);
  assert.match(dashboard,/это не подтверждает полноту календаря/);
  assert.match(dashboard,/Footbolno \(CC BY 4\.0\)/);
  assert.match(dashboard,/href="https:\/\/footbolno\.ru\/otkrytye-dannye"/);
  assert.match(dashboard,/Опубликованных прогнозов/);
  const matches=read('../app/(console)/matches/page.tsx');
  assert.match(matches,/Последние сохранённые результаты РПЛ/);
  assert.match(matches,/не текущая лента РПЛ/);
  assert.match(matches,/до восьми последних таких записей/);
});

test('owner login and unconfigured setup describe current private milestone',()=>{
  for(const path of ['../app/login/page.tsx','../app/setup/page.tsx']){
    const view=read(path);
    assert.match(view,/M4 · ЗАКРЫТОЕ ПРОГНОЗИРОВАНИЕ/);
    assert.doesNotMatch(view,/M[123] · ПРИНЯТ/);
  }
  assert.match(read('../app/login/page.tsx'),/LoginButton/);
});
