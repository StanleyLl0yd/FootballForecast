'use client';
import {useRef, useState} from 'react';
import {useRouter} from 'next/navigation';

const messages: Record<string,string> = {
  COMPLETED: 'Цикл завершён. Проверьте обновлённую историю прогнозов.',
  PARTIAL: 'Цикл завершён частично. Проверьте историю перед новым запуском.',
  BUSY: 'Другой цикл уже выполняется. Новый не запущен.',
  REFUSED: 'Запрос отклонён.',
  UNAVAILABLE: 'Ручной запуск пока недоступен.',
  UNKNOWN: 'Результат не подтверждён. Проверьте историю; автоматического повтора не будет.',
};

export function OwnerWindowRefresh() {
  const router = useRouter();
  const running = useRef(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  async function refresh() {
    if (running.current) return;
    running.current = true;
    setBusy(true);
    setMessage('');
    try {
      const result = await fetch('/api/owner/window-refresh', {method:'POST', cache:'no-store'});
      const data = await result.json();
      const code = typeof data?.code === 'string' && Object.hasOwn(messages, data.code)
        ? data.code : 'UNKNOWN';
      setMessage(messages[code]);
      if (code === 'COMPLETED' || code === 'PARTIAL') router.refresh();
    } catch { setMessage(messages.UNKNOWN); }
    finally { running.current = false; setBusy(false); }
  }
  return <>
    <button className="primary-action" type="button" disabled={busy} onClick={refresh}>
      {busy ? 'Выполняется проверка…' : 'Обновить ближайший тур сейчас'}
    </button>
    <p>Проверка не гарантирует новую версию прогноза. Повторные записи не создаются.</p>
    <p role="status" aria-live="polite">{message}</p>
  </>;
}
