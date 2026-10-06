import { useEffect, useRef } from "react";
import { render, type TemplateResult } from "lit";

interface LitViewProps {
  template: TemplateResult;
}

/** Wyświetla szablon Lit w historii Storybook dla React, bez opakowania w drzewo Reacta. */
export function LitView({ template }: LitViewProps) {
  const host = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (host.current) render(template, host.current);
  }, [template]);
  return <div ref={host} />;
}
