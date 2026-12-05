import { spawn } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const CATEGORIES = ["performance", "accessibility", "best-practices", "seo"];
export const THRESHOLDS = {
  mobile: { score: 1, lcp: 2000, cls: 0.02, tbt: 150 },
  desktop: { score: 0.98, lcp: 1000 },
};

const median = (values) => [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)];

/** Jeden przebieg Lighthouse; zwraca wyniki kategorii i metryki z raportu JSON. */
async function run(url, preset) {
  const directory = mkdtempSync(join(tmpdir(), "lighthouse-"));
  const output = join(directory, "report.json");
  const args = [url, "--quiet", "--output=json", `--output-path=${output}`, "--chrome-flags=--headless --no-sandbox", `--only-categories=${CATEGORIES.join(",")}`];
  if (preset === "desktop") args.push("--preset=desktop");
  const result = await new Promise((resolve) => {
    const child = spawn("lighthouse", args);
    let stderr = "";
    child.stderr.on("data", (chunk) => { stderr += chunk; });
    child.on("close", (status) => resolve({ status, stderr }));
  });
  try {
    if (result.status !== 0) throw new Error(`lighthouse zakończył się kodem ${result.status}: ${result.stderr.slice(-300)}`);
    const report = JSON.parse(readFileSync(output, "utf8"));
    const audit = (id) => report.audits[id].numericValue;
    return { scores: Object.fromEntries(CATEGORIES.map((name) => [name, report.categories[name].score])), lcp: audit("largest-contentful-paint"), cls: audit("cumulative-layout-shift"), tbt: audit("total-blocking-time") };
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
}

/** Mediana z kilku przebiegów dla każdej wartości osobno. */
export function medianOf(runs) {
  return { scores: Object.fromEntries(CATEGORIES.map((name) => [name, median(runs.map((item) => item.scores[name]))])), lcp: median(runs.map((item) => item.lcp)), cls: median(runs.map((item) => item.cls)), tbt: median(runs.map((item) => item.tbt)) };
}

export function lighthouseErrors(path, preset, result) {
  const limit = THRESHOLDS[preset];
  const errors = Object.entries(result.scores).filter(([, score]) => score < limit.score).map(([name, score]) => `${path} (${preset}): ${name} ${Math.round(score * 100)} poniżej ${limit.score * 100}`);
  if (result.lcp > limit.lcp) errors.push(`${path} (${preset}): LCP ${Math.round(result.lcp)} ms powyżej ${limit.lcp} ms`);
  if (limit.cls !== undefined && result.cls > limit.cls) errors.push(`${path} (${preset}): CLS ${result.cls.toFixed(3)} powyżej ${limit.cls}`);
  if (limit.tbt !== undefined && result.tbt > limit.tbt) errors.push(`${path} (${preset}): TBT ${Math.round(result.tbt)} ms powyżej ${limit.tbt} ms`);
  return errors;
}

export async function measure(baseUrl, path, preset, runs = 3) {
  const results = [];
  for (let index = 0; index < runs; index += 1) results.push(await run(`${baseUrl}${path}`, preset));
  return medianOf(results);
}
