import { Fragment, useState, type ReactNode } from 'react';
import { Check, Copy } from 'lucide-react';
import styles from '../features/AiChat.module.css';

function renderInline(text: string): ReactNode[] {
  const tokens = text.split(/(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[[0-9]+\])/g);
  return tokens.map((part, idx) => {
    if (!part) return null;
    if (part.startsWith('`') && part.endsWith('`') && part.length >= 2) {
      return (
        <code key={idx} className={styles.inlineCode}>
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.startsWith('**') && part.endsWith('**') && part.length >= 4) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith('*') && part.endsWith('*') && part.length >= 3) {
      return <em key={idx}>{part.slice(1, -1)}</em>;
    }
    if (/^\[[0-9]+\]$/.test(part)) {
      return (
        <span key={idx} className={styles.citationTag}>
          {part}
        </span>
      );
    }
    return <Fragment key={idx}>{part}</Fragment>;
  });
}

function CodeBlock({ code, lang }: { code: string; lang: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <div className={styles.codeBlock}>
      <div className={styles.codeHeader}>
        <span>{lang || 'sequence / code'}</span>
        <button
          type="button"
          className={styles.codeCopy}
          onClick={() => {
            void navigator.clipboard
              ?.writeText(code)
              .then(() => {
                setCopied(true);
                setTimeout(() => setCopied(false), 1500);
              })
              .catch(() => {});
          }}
        >
          {copied ? <Check size={12} /> : <Copy size={12} />}
          {copied ? 'Copied' : 'Copy'}
        </button>
      </div>
      <pre className={styles.codePre}>
        <code>{code}</code>
      </pre>
    </div>
  );
}

function renderTextBlocks(block: string, keyPrefix: string): ReactNode[] {
  const lines = block.split(/\r?\n/);
  const elements: ReactNode[] = [];
  let listItems: { ordered: boolean; text: string }[] = [];
  let listType: 'ul' | 'ol' | null = null;
  let paragraphLines: string[] = [];

  const flushParagraph = () => {
    if (paragraphLines.length === 0) return;
    elements.push(
      <p key={`${keyPrefix}-p-${elements.length}`}>{renderInline(paragraphLines.join(' '))}</p>,
    );
    paragraphLines = [];
  };

  const flushList = () => {
    if (listItems.length === 0 || !listType) return;
    const Tag = listType;
    elements.push(
      <Tag key={`${keyPrefix}-l-${elements.length}`} className={styles.mdList}>
        {listItems.map((item, idx) => (
          <li key={idx}>{renderInline(item.text)}</li>
        ))}
      </Tag>,
    );
    listItems = [];
    listType = null;
  };

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) {
      flushParagraph();
      flushList();
      continue;
    }
    const headingMatch = line.match(/^#{1,4}\s+(.+)$/);
    if (headingMatch) {
      flushParagraph();
      flushList();
      elements.push(
        <h4 key={`${keyPrefix}-h-${elements.length}`} className={styles.mdHeading}>
          {renderInline(headingMatch[1])}
        </h4>,
      );
      continue;
    }
    const ulMatch = line.match(/^[-*•]\s+(.+)$/);
    if (ulMatch) {
      flushParagraph();
      if (listType === 'ol') flushList();
      listType = 'ul';
      listItems.push({ ordered: false, text: ulMatch[1] });
      continue;
    }
    const olMatch = line.match(/^[0-9]+[.)]\s+(.+)$/);
    if (olMatch) {
      flushParagraph();
      if (listType === 'ul') flushList();
      listType = 'ol';
      listItems.push({ ordered: true, text: olMatch[1] });
      continue;
    }
    flushList();
    paragraphLines.push(line);
  }
  flushParagraph();
  flushList();
  return elements;
}

export function ChatMarkdown({ content }: { content: string }) {
  const segments = content.split(/(```[\s\S]*?```)/g);
  return (
    <div className={styles.markdown}>
      {segments.map((segment, index) => {
        if (segment.startsWith('```') && segment.endsWith('```') && segment.length >= 6) {
          const inner = segment.slice(3, -3);
          const firstNewline = inner.indexOf('\n');
          const lang = firstNewline >= 0 ? inner.slice(0, firstNewline).trim() : '';
          const code = (firstNewline >= 0 ? inner.slice(firstNewline + 1) : inner).trimEnd();
          return <CodeBlock key={`code-${index}`} code={code} lang={lang} />;
        }
        return <Fragment key={`txt-${index}`}>{renderTextBlocks(segment, `b-${index}`)}</Fragment>;
      })}
    </div>
  );
}
