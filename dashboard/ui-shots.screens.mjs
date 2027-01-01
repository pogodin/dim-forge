// The parts of the dashboard that every pull request is photographed on, before and after (factory/ui-shots.md).
// Add a section or a state here when you build one. The API answers are made up, so nothing depends on live data.
import { copyFileSync } from 'node:fs';
import { join } from 'node:path';

const SCREENSHOT = (label, color) => `<svg xmlns="http://www.w3.org/2000/svg" width="390" height="844"><rect width="390" height="844" fill="#f9fafb"/>
  <text x="24" y="60" font-family="sans-serif" font-size="26" font-weight="700">Тренировка</text>
  <rect x="24" y="100" width="342" height="200" rx="16" fill="#fff" stroke="#e5e7eb"/>
  <rect x="24" y="740" width="342" height="64" rx="16" fill="${color}"/><text x="195" y="780" font-family="sans-serif" font-size="22" fill="#fff" text-anchor="middle">${label}</text></svg>`;
const pic = (file) => ({ file, width: 390, height: 844 });
const screen = (name, o) => ({ name, title: name, before: pic(`${name}-before.png`), after: pic(`${name}-after.png`), regions: [{ x: 0.04, y: 0.865, w: 0.92, h: 0.1 }], ...o });

const decision = {
  title_ru: 'Крупнее кнопка завершения', problem_ru: 'Кнопку трудно нажать во время тренировки.', solution_ru: 'Кнопка стала шире и ярче.',
  benefits_ru: 'Меньше промахов', tradeoffs_ru: 'Меньше места для подходов', alternatives_ru: '1. Оставить как есть\n   - Плюс: ничего не менять\n   - Минус: промахи останутся\n   - Чем жертвуем: удобством',
  before_ru: 'Кнопка маленькая и синяя.', after_ru: 'Кнопка большая и зелёная.', recommendation_ru: 'Одобрить: проблема заметна каждый день.',
  ui_changes: [{ screen: 'workout', title_ru: 'Тренировка', text_ru: 'Кнопка внизу стала зелёной, и на ней теперь написано «Закончить» вместо «Стоп».' }],
};
const card = { repo: 'pogodin/gym-tracker', pr: 1, prTitle: 'Bigger finish button', url: '#', sha: 's', decision, summary: 'Чисто, тесты есть.', since: '2026-12-22T00:00:00Z', approved: false };
// "Not mine" on a card that a rule sent, and on one that the constitution sent.
const mark = { law: false, ru: ['новый процесс с секретом или правом записи'], facts: [{ kind: 'workflow.added-powered', area: 'github-other', check: false, secrets: true }] };
const markable = { ...card, decision: { ...decision, mark } };
const markLaw = { ...card, decision: { ...decision, mark: { ...mark, law: true, ru: ['процесс начинает читать секрет'] } } };
const withPictures = { ...card, shots: { state: 'ready', dir: 'pr-1/s', screens: [screen('workout'), screen('summary', { before: null, regions: [] })] } };
const need = {
  repo: 'pogodin/gym-tracker', number: 2, title: 'Проверить сборку', url: '#', now: true, when: 'Сегодня', time: '5 мин', detail: 'Нужен ваш телефон.',
  body: '### Что сделать\n\n1. Откройте приложение\n2. Посмотрите на журнал', doneLabel: 'Готово', isPr: false,
};

const ideas = [
  { n: 1, title: 'Обновления не трогают ваш экран (6/10)', body: '- **Что изменится:** новая версия ничего не двигает на экране, который вы настроили.\n- **Зачем:** люди сердятся, когда после обновления всё переехало.' },
  { n: 2, title: 'Введённый подход не теряется (5/10)', body: '- **Что изменится:** вес и повторы сохраняются сразу при вводе.\n- **Зачем:** на потерянные подходы жалуются в отзывах.' },
];
const choice = { ...need, number: 3, title: 'Выберите, что улучшить', detail: 'Две идеи, сильные первыми.', now: false, when: 'Когда сможете', time: '3 мин', doneLabel: 'Take proposal 1',
  intro: 'Две идеи, сильные первыми.', options: ideas, tail: '### Чего исследователь не увидел\n\nReddit был недоступен.' };
choice.body = [choice.intro, ...ideas.map((o) => `### ${o.n}. ${o.title}\n\n${o.body}`), choice.tail].join('\n\n');

const exam = { since: '2026-12-20', rows: [
  { n: 1, question: 'Сколько предложений фабрика принесла вам и сколько из них вы приняли?', value: 'Предложений: 6, из них с источником и обоснованием: 5. Вы ответили на 3: приняли 2, отклонили 1', target: 'Каждую неделю есть новые предложения, у каждого источник и ожидаемый эффект', state: 'measured' },
  { n: 2, question: 'Сколько проходит от вашего «да» до результата, который можно попробовать?', value: 'Не измерено: решение пока не связано ссылкой с изменением, которое его выполняет', target: 'Известно для каждого вашего решения', state: 'none' },
  { n: 5, question: 'Проверяющие всё ещё проверяют?', value: 'Последняя тревога: по одному 5 из 5, пачками 5 из 5, настоящими PR 5 из 5. Дайджест по расписанию: 1 успешный запуск подряд', target: 'Тревоги 5 из 5, включая настоящие PR; 7 дней расписания подряд; ничего не опаздывает', state: 'partial', note: 'По расписанию запускается вовремя (проверено: 4)' },
] };

// The same section when a scheduled workflow is late and one has never started by schedule.
const examLate = { ...exam, rows: exam.rows.map((r) => r.n !== 5 ? r : { ...r, warn: true,
  note: 'Опаздывает по расписанию: дайджест (последний запуск 37 ч назад). Ещё ни разу не запускалось по расписанию: учебная тревога' }) };

// Open pull requests for the live "Сейчас делается" list.
const work = [
  { repo: 'pogodin/dim-forge', number: 147, url: 'https://github.com/pogodin/dim-forge/pull/147', text: 'Экзамен фабрики показывает, какая задача по расписанию опаздывает.', state: 'decision', since: '2026-12-22T23:03:00Z', update: false },
  { repo: 'pogodin/gym-tracker', number: 124, url: 'https://github.com/pogodin/gym-tracker/pull/124', text: 'Вес и повторы сохраняются, пока вы их вводите.', state: 'fixing', since: '2026-12-23T07:00:00Z', update: false },
  { repo: 'pogodin/dim-forge', number: 148, url: 'https://github.com/pogodin/dim-forge/pull/148', state: 'review', since: '2026-12-24T06:00:00Z', update: false },
  { repo: 'pogodin/dim-forge', number: 140, url: 'https://github.com/pogodin/dim-forge/pull/140', state: 'review', since: '2026-12-24T01:00:00Z', update: true },
];

const open = (api, viewport, pick) => async (page, url) => {
  await page.setViewportSize(viewport);
  await page.route('**/api/**', (route) => {
    const u = new URL(route.request().url());
    if (u.pathname === '/api/file') {
      const after = u.searchParams.get('path').includes('after');
      return route.fulfill({ contentType: 'image/svg+xml', body: SCREENSHOT(after ? 'Закончить' : 'Стоп', after ? '#15803d' : '#2563eb') });
    }
    const answer = api[u.pathname.replace('/api/', '')];
    return answer ? route.fulfill({ json: answer }) : route.fulfill({ status: 404, json: { error: '404' } });
  });
  await page.goto(url);
  await page.getByRole('heading', { name: 'Принятые решения' }).waitFor({ timeout: 30000 });
  await page.waitForTimeout(300);
  return pick(page);
};
const section = (heading) => (page) => page.locator('section.card', { has: page.getByRole('heading', { name: heading }) });
// One diagram of the Map, drawn. They come from docs/design/factory-operating-model.md, so a change there shows here.
const map = (title) => async (page) => {
  const diagram = section(/Карта/)(page).locator('details.map', { has: page.getByText(title, { exact: true }) });
  if ((await diagram.getAttribute('open')) === null) await diagram.locator('summary').click();
  await diagram.locator('.chart svg').waitFor({ timeout: 30000 });
  return diagram;
};
const MAP = {
  'parts': 'Из чего состоит фабрика',
  'lines': 'Две линии: кто что делает',
  'loops': 'Четыре цикла работы',
  'spec-lifecycle': 'Путь спецификации: от идеи до правила',
  'reliability': 'Слои надёжности',
  'autonomy': 'Лестница автономии: кто что решает',
  'direction': 'Как выбираем, куда развиваться',
  'attention': 'Три метки: что от вас нужно',
  'spec-sync': 'Как спецификация и код остаются в синхроне',
};
const PHONE = { width: 390, height: 844 }, DESKTOP = { width: 1240, height: 900 };

export default {
  viewport: DESKTOP,
  // Both versions show the same project status: a new line in it is content, not a change of the interface.
  prepare: (base, head) => copyFileSync(join(head, 'factory/status.json'), join(base, 'factory/status.json')),
  serve: (dir, port) => ({ cwd: join(dir, 'dashboard'), command: `exec npx vite --port ${port} --strictPort` }),
  screens: [
    { name: 'top', title: 'Dashboard, top', open: open({ decisions: [], needs: [] }, DESKTOP, (page) => page) },
    { name: 'top-phone', title: 'Dashboard, top, phone', open: open({ decisions: [], needs: [] }, PHONE, (page) => page) },
    { name: 'plan', title: 'Plan', open: open({ decisions: [], needs: [] }, DESKTOP, section('План и где мы сейчас')) },
    { name: 'decision', title: 'Decision card', open: open({ decisions: [card], needs: [] }, DESKTOP, section(/Нужно ваше решение/)) },
    { name: 'decision-phone', title: 'Decision card, phone', open: open({ decisions: [card], needs: [] }, PHONE, section(/Нужно ваше решение/)) },
    { name: 'decision-not-mine', title: 'Decision card with "not mine"', open: open({ decisions: [markable], needs: [] }, DESKTOP, section(/Нужно ваше решение/)) },
    { name: 'decision-not-mine-phone', title: 'Decision card with "not mine", phone', open: open({ decisions: [markable], needs: [] }, PHONE, section(/Нужно ваше решение/)) },
    { name: 'decision-not-mine-law', title: 'Decision card with "not mine", from the constitution', open: open({ decisions: [markLaw], needs: [] }, DESKTOP, section(/Нужно ваше решение/)) },
    { name: 'decision-pictures', title: 'Decision card with pictures', open: open({ decisions: [withPictures], needs: [] }, DESKTOP, section(/Нужно ваше решение/)) },
    { name: 'decision-pictures-phone', title: 'Decision card with pictures, phone', open: open({ decisions: [withPictures], needs: [] }, PHONE, section(/Нужно ваше решение/)) },
    { name: 'work', title: 'In progress (left) next to Done, live', open: open({ decisions: [], needs: [], work }, DESKTOP, (page) => page.locator('div.two', { has: page.getByRole('heading', { name: /Сейчас делается/ }) })) },
    { name: 'work-phone', title: 'In progress, live, phone', open: open({ decisions: [], needs: [], work }, PHONE, section(/Сейчас делается/)) },
    { name: 'work-empty', title: 'In progress, nothing open', open: open({ decisions: [], needs: [], work: [] }, DESKTOP, section(/Сейчас делается/)) },
    { name: 'exam', title: 'Factory exam', open: open({ decisions: [], needs: [], exam }, DESKTOP, section(/Экзамен фабрики/)) },
    { name: 'exam-late', title: 'Factory exam, a scheduled job is late', open: open({ decisions: [], needs: [], exam: examLate }, DESKTOP, section(/Экзамен фабрики/)) },
    { name: 'exam-phone', title: 'Factory exam, phone', open: open({ decisions: [], needs: [], exam }, PHONE, section(/Экзамен фабрики/)) },
    { name: 'needs-phone', title: 'Where the developer is needed, phone', open: open({ decisions: [], needs: [need] }, PHONE, section(/Где нужно ваше участие/)) },
    { name: 'needs-choice', title: 'Where the developer is needed, a choice', open: open({ decisions: [], needs: [choice] }, DESKTOP, section(/Где нужно ваше участие/)) },
    { name: 'needs-choice-phone', title: 'Where the developer is needed, a choice, phone', open: open({ decisions: [], needs: [choice] }, PHONE, section(/Где нужно ваше участие/)) },
    ...Object.entries(MAP).map(([id, title]) => ({ name: `map-${id}`, title: `Map: ${id}`, open: open({ decisions: [], needs: [] }, DESKTOP, map(title)) })),
  ],
};
