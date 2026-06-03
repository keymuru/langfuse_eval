import { useState } from "react";
import { Copy, Check } from "lucide-react";

interface CodeBlockProps {
  language: string;
  code: string;
}

export function CodeBlock({ language, code }: CodeBlockProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="rounded-[var(--radius-md)] overflow-hidden border border-[var(--border)] my-3">
      <div className="code-header">
        <span>{language}</span>
        <button onClick={handleCopy}>
          {copied ? (
            <>
              <Check size={12} className="text-[var(--success)]" />
              Copied!
            </>
          ) : (
            <>
              <Copy size={12} />
              Copy
            </>
          )}
        </button>
      </div>
      <pre className="!m-0 !rounded-none !border-0 !bg-[var(--bg-secondary)]">
        <code className={`language-${language}`}>{code}</code>
      </pre>
    </div>
  );
}
