// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/tests/hooks.test.tsx
// Responsibility:   Implements hooks.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { act } from "react";
import { describe, expect, it, vi } from "vitest";
import { useReducedMotion } from "../src/hooks/use-reduced-motion.ts";
import { useReveal } from "../src/hooks/use-reveal.ts";
import { mount, matchMedia, q } from "./support/dom.tsx";

function Motion() {
  return <output>{String(useReducedMotion())}</output>;
}

describe("useReducedMotion", () => {
  it("bierze ustawienie systemu, gdy konto nic nie narzuca", () => {
    matchMedia(true);
    mount(<Motion />);
    expect(q("output").textContent).toBe("true");
  });

  it("przełącznik konta ma pierwszeństwo w obie strony i reaguje na zmianę atrybutu", async () => {
    matchMedia(true);
    document.documentElement.dataset["reducedMotion"] = "false";
    mount(<Motion />);
    expect(q("output").textContent).toBe("false");
    await act(async () => {
      document.documentElement.dataset["reducedMotion"] = "true";
      await Promise.resolve();
    });
    expect(q("output").textContent).toBe("true");
  });

  it("działa bez matchMedia", () => {
    (window as { matchMedia?: unknown }).matchMedia = undefined;
    mount(<Motion />);
    expect(q("output").textContent).toBe("false");
  });
});

type ObserverCallback = (entries: { isIntersecting: boolean; target: Element }[]) => void;

function Reveal({ index, once }: { index?: number; once?: boolean }) {
  const reveal = useReveal({
    ...(index === undefined ? {} : { index }),
    ...(once === undefined ? {} : { once }),
  });
  return (
    <p ref={reveal.ref} {...reveal.props}>
      tekst
    </p>
  );
}

describe("useReveal", () => {
  it("pokazuje treść od razu przy ograniczonym ruchu", () => {
    matchMedia(true);
    mount(<Reveal />);
    expect(q("p").getAttribute("data-visible")).toBe("true");
  });

  it("pokazuje treść od razu, gdy nie ma IntersectionObserver", () => {
    matchMedia(false);
    vi.stubGlobal("IntersectionObserver", undefined);
    mount(<Reveal />);
    expect(q("p").getAttribute("data-visible")).toBe("true");
    vi.unstubAllGlobals();
  });

  it("czeka na wejście w kadr, ustawia opóźnienie kaskady i odpina obserwatora", () => {
    matchMedia(false);
    let callback: ObserverCallback = () => undefined;
    const disconnect = vi.fn();
    vi.stubGlobal(
      "IntersectionObserver",
      class {
        constructor(cb: ObserverCallback) {
          callback = cb;
        }
        observe = vi.fn();
        disconnect = disconnect;
      },
    );
    mount(<Reveal index={9} />);
    const element = q("p");
    expect(element.getAttribute("data-visible")).toBe("false");
    expect(element.style.getPropertyValue("--nx-stagger-delay")).toContain("* 4");
    act(() => {
      callback([{ isIntersecting: true, target: element }]);
    });
    expect(element.getAttribute("data-visible")).toBe("true");
    expect(disconnect).toHaveBeenCalled();
    vi.unstubAllGlobals();
  });

  it("w trybie wielokrotnym chowa treść po wyjściu z kadru", () => {
    matchMedia(false);
    let callback: ObserverCallback = () => undefined;
    vi.stubGlobal(
      "IntersectionObserver",
      class {
        constructor(cb: ObserverCallback) {
          callback = cb;
        }
        observe = vi.fn();
        disconnect = vi.fn();
      },
    );
    mount(<Reveal once={false} />);
    const element = q("p");
    act(() => {
      callback([{ isIntersecting: true, target: element }]);
    });
    expect(element.getAttribute("data-visible")).toBe("true");
    act(() => {
      callback([{ isIntersecting: false, target: element }]);
    });
    expect(element.getAttribute("data-visible")).toBe("false");
    vi.unstubAllGlobals();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
