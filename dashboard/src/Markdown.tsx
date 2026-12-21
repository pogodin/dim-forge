import ReactMarkdown from 'react-markdown';
import { DEFAULT_REPOS } from '../server/decisions';
import { parseRepoFileUrl } from '../server/files';

/** Images from the factory repos go through /api/file (works for the private repo too); other images and links stay as they are. */
export function imageSrc(url: string): string {
  const f = parseRepoFileUrl(url, DEFAULT_REPOS);
  return f ? `/api/file?${new URLSearchParams({ repo: f.repo, ref: f.ref, path: f.path })}` : url;
}

/** Issue text as the dashboard shows it. Raw HTML is not rendered (react-markdown default), so issue text can't inject markup. */
export default function Markdown({ text }: { text: string }) {
  return (
    <div className="md">
      <ReactMarkdown
        components={{
          a: ({ href, children }) => <a href={href} target="_blank" rel="noreferrer">{children}</a>,
          img: ({ src, alt }) => {
            const s = imageSrc(String(src ?? ''));
            return (
              <a className="shot" href={s} target="_blank" rel="noreferrer" title="Открыть крупно">
                <img src={s} alt={alt ?? ''} loading="lazy" />
                {alt && <span>{alt}</span>}
              </a>
            );
          },
        }}
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}
