import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';

const read=path=>readFileSync(new URL(path,import.meta.url),'utf8');
const readme=read('../README.md');
const shell=read('../apps/web/components/shell.tsx');
const admin=read('../apps/web/app/(console)/admin/page.tsx');
const models=read('../apps/web/app/(console)/models/page.tsx');
const login=read('../apps/web/app/login/page.tsx');
const setup=read('../apps/web/app/setup/page.tsx');
const dataCenter=read('../apps/web/app/(console)/data/page.tsx');

test('public shell and README report current M4 and preserve accepted milestone history',()=>{
  assert.match(shell,/РПЛ · Сезон 2026\/27/);
  assert.match(admin,/M4 · 5\/8 · Закрытое прогнозирование/);
  assert.doesNotMatch(shell,/M2 · Принят · M3 · Исследование/);
  const current=readme.match(/Актуальный статус \((\d{2})\.(\d{2})\.(\d{4})\): M0–M3 приняты; M4 открыт, 5\/8/);
  assert.ok(current,'README must state the dated current M4 status');
  assert.ok(read('../ROADMAP.md').includes('**Current: '+current[3]+'-'+current[2]+'-'+current[1]+'. M0/M1/M2/M3 ACCEPTED; M4 OPEN 5/8'), 'README and roadmap current dates/status must agree');
  assert.match(readme,/Архивные сведения M0–M3/);
  assert.doesNotMatch(shell,/M0 · Подготовка данных/);
  assert.match(readme,/M1 ACCEPTED \(02\.11\.2026\)/);
  assert.match(readme,/M0 принят 29\.10\.2026/);
  assert.match(readme,/M2 ACCEPTED \(09\.11\.2026\)/);
  assert.match(readme,/4 полных снимка по 720 матчей \(2880 записей\)/);
  assert.match(readme,/616 матчей \(583 завершённых, 33 запланированных\)/);
  assert.match(readme,/104 будущих матча/);
  assert.match(readme,/Утверждённых и опубликованных моделей, прогнозов и подтверждённой точности пока нет/);
  assert.match(readme,/M2 принят 09\.11\.2026/);
  assert.doesNotMatch(readme,/База РПЛ ещё пустая|Статус: M0, разработка|M1 начинается исключительно/);
});

test('owner admin page does not advertise obsolete M0 or disabled protected ingestion',()=>{
  assert.match(admin,/M1: защищённая проверка данных/);
  assert.match(admin,/GitHub Actions/);
  assert.match(admin,/Из веб-интерфейса нельзя запускать импорт/);
  assert.match(admin,/M2 принят 09\.11\.2026/);
  assert.doesNotMatch(admin,/M2 не начат/);
  assert.doesNotMatch(admin,/M0: разработка|Импорт, обучение и управление источниками остаются выключенными/);
});

test('auth and model screens accurately describe current M4 and publication restrictions',()=>{
  assert.match(login,/АДМИНИСТРИРОВАНИЕ \/ M4 · ЗАКРЫТОЕ ПРОГНОЗИРОВАНИЕ/);
  assert.match(login,/Закрытые прогнозы не публикуются/);
  assert.match(dataCenter,/M1 ПРИНЯТ \/ РЕЕСТР ИСТОЧНИКОВ/);
  assert.match(dataCenter,/Этап проекта<\/span><strong>M4 · 5\/8<\/strong>/);
  assert.match(dataCenter,/M2 принят 09\.11\.2026/);
  assert.match(setup,/FOOTBALLFORECAST \/ M4 · ЗАКРЫТОЕ ПРОГНОЗИРОВАНИЕ/);
  assert.match(models,/Обучающая выборка/);
  assert.match(models,/Poisson · действующая приватная модель/);
  assert.match(models,/Публичная публикация запрещена/);
  assert.match(models,/Повторное использование контрольного сезона 2025\/26 запрещено/);
  const research=read('../apps/web/app/(console)/admin/research/page.tsx');
  assert.match(research,/await requireOwner\(\)/);
  assert.match(research,/TRAIN_ONLY_UNAPPROVED/);
  assert.match(research,/2025\/26/);
  const viewer=read('../apps/web/components/research-lock-viewer.tsx');
  assert.match(viewer,/Файл обрабатывается исключительно в браузере/);
  assert.doesNotMatch(viewer,/fetch\(|supabase\.from\(|createClient\(/);
  assert.doesNotMatch(models,/отсутствуют лицензированный датасет/);
});
