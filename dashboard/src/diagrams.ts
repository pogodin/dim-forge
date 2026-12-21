/** A diagram shown in the dashboard "Карта" section. */
export type Diagram = { title: string; code: string };

/**
 * Picks the Mermaid diagrams out of a Markdown document. Only a diagram with a
 * `<!-- map: Russian title -->` comment on the line before its code fence is shown,
 * so docs decide what reaches the dashboard and how it is named.
 */
export function extractDiagrams(markdown: string): Diagram[] {
  const re = /<!--\s*map:\s*(.+?)\s*-->\r?\n```mermaid\r?\n([\s\S]*?)\r?\n```/g;
  return [...markdown.matchAll(re)].map((m) => ({ title: m[1], code: m[2] }));
}
