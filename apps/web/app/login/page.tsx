import {configured} from '@/lib/auth';
import {LoginButton} from '@/components/login-button';
import Link from 'next/link';
import {ownerReturnIntent} from '@/lib/owner-return-intent';

export const dynamic = 'force-dynamic';
export default async function Login({searchParams}:{searchParams:Promise<Record<string,string|string[]|undefined>>}){
  const enabled=configured();
  const intent=ownerReturnIntent((await searchParams).return);
  return <main className="auth-container"><div className="auth-card">
    <div className="logo-mark">F<span>F</span></div>
    <p className="eyebrow">АДМИНИСТРИРОВАНИЕ / M4 · ЗАКРЫТОЕ ПРОГНОЗИРОВАНИЕ</p>
    <h1>Вход администратора</h1>
    <p>Публичный каталог открыт всем без учётной записи. Закрытые прогнозы не публикуются; административный доступ только для владельца.</p>
    {enabled ? <LoginButton returnIntent={intent} /> :
      <p className="fine-print">Административный вход пока не настроен. Изменение данных и запуск обучения недоступны.</p>}
    <Link className="back-link" href="/dashboard">Вернуться к публичному обзору →</Link>
  </div></main>;
}
