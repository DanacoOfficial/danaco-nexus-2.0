// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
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
