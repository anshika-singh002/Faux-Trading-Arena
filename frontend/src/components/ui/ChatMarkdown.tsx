/**
 * The small Markdown subset the coach uses (bold, italic, code, bullets, headings),
 * rendered as React elements. Text is never injected as HTML: replies contain news
 * headlines and AI output, neither of which can be trusted.
 */
import { Fragment, type ReactNode } from "react";

const INLINE = /(\*\*[^*]+\*\*|`[^`]+`|(?<!\w)_[^_]+_(?!\w)|\*[^*\s][^*]*\*)/g;

function inline(text: string): ReactNode[] {
  return text.split(INLINE).map((part, i) => {
    if (i % 2 === 0) return <Fragment key={i}>{part}</Fragment>;
    if (part.startsWith("**")) return <strong key={i} style={{ color: "var(--color-text)" }}>{inline(part.slice(2, -2))}</strong>;
    if (part.startsWith("`")) {
      return (
        <code key={i} style={{ fontFamily: "var(--font-mono)", background: "var(--color-surface-2)", padding: "1px 4px", borderRadius: 3, fontSize: "0.85em" }}>
          {part.slice(1, -1)}
        </code>
      );
    }
    return <em key={i}>{inline(part.slice(1, -1))}</em>;
  });
}

export function ChatMarkdown({ text }: { text: string }) {
  return (
    <div style={{ overflowWrap: "anywhere" }}>
      {text.split("\n").map((line, i) => {
        if (line.trim() === "") return <div key={i} style={{ height: 6 }} />;
        const bullet = line.match(/^\s*(?:[-*•]|(\d+)\.)\s+(.*)$/);
        if (bullet) {
          return (
            <div key={i} style={{ display: "flex", gap: 8, marginBottom: 2 }}>
              <span style={{ color: "var(--color-brand)", flexShrink: 0 }}>{bullet[1] ? `${bullet[1]}.` : "•"}</span>
              <span>{inline(bullet[2])}</span>
            </div>
          );
        }
        const heading = line.match(/^#{1,6}\s+(.*)$/);
        if (heading) return <div key={i} style={{ fontWeight: 700, color: "var(--color-text)", margin: "4px 0" }}>{inline(heading[1])}</div>;
        return <div key={i} style={{ marginBottom: 2 }}>{inline(line)}</div>;
      })}
    </div>
  );
}
