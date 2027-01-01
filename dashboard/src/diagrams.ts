/** A diagram shown in the dashboard "Карта" section. */
export type Diagram = { id: string; code: string };

/**
 * Picks the Mermaid diagrams out of a Markdown document. Only a diagram with a
 * `<!-- map: id -->` comment on the line before its code fence is shown, so docs decide
 * what reaches the dashboard. Docs stay in English; the Russian title for each id is in TITLES.
 */
export function extractDiagrams(markdown: string): Diagram[] {
  const re = /<!--\s*map:\s*([a-z0-9-]+)\s*-->\r?\n```mermaid\r?\n([\s\S]*?)\r?\n```/g;
  return [...markdown.matchAll(re)].map((m) => ({ id: m[1], code: m[2] }));
}

/** What the developer sees as the name of each diagram. A diagram without an entry shows its id. */
export const TITLES: Record<string, string> = {
  parts: 'Из чего состоит фабрика',
  lines: 'Две линии: кто что делает',
  loops: 'Четыре цикла работы',
  'spec-lifecycle': 'Путь спецификации: от идеи до правила',
  reliability: 'Слои надёжности',
  autonomy: 'Лестница автономии: кто что решает',
  direction: 'Как выбираем, куда развиваться',
  attention: 'Три метки: что от вас нужно',
  'spec-sync': 'Как спецификация и код остаются в синхроне',
};
