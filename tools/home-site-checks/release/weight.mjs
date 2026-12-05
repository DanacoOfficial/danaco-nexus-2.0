import { readFileSync } from "node:fs";
import { join } from "node:path";
import { gzipSync } from "node:zlib";
import { loadPages } from "../html.mjs";

export const LIMITS = { totalBytes: 350 * 1024, scriptBytes: 150 * 1024 };

const gzipSize = (path) => gzipSync(readFileSync(path)).length;

/** Waga pierwszego wczytania strony bez mediów: HTML, CSS i JS po kompresji gzip. */
export function pageWeights(dist) {
  return loadPages(dist).map((page) => {
    const html = gzipSync(readFileSync(join(dist, page.file))).length;
    const styles = page.root.querySelectorAll('link[rel="stylesheet"]').map((node) => node.getAttribute("href"));
    const scripts = page.root.querySelectorAll("script[src]").map((node) => node.getAttribute("src"));
    const size = (reference) => (reference.startsWith("/") ? gzipSize(join(dist, reference)) : 0);
    const css = styles.reduce((sum, reference) => sum + size(reference), 0);
    const js = scripts.reduce((sum, reference) => sum + size(reference), 0);
    return { path: page.path, total: html + css + js, script: js };
  });
}

export function weightErrors(weights) {
  return weights.flatMap(({ path, total, script }) => [
    ...(total > LIMITS.totalBytes ? [`${path}: HTML+CSS+JS ${total} B przekracza ${LIMITS.totalBytes} B`] : []),
    ...(script > LIMITS.scriptBytes ? [`${path}: JS ${script} B przekracza ${LIMITS.scriptBytes} B`] : []),
  ]);
}
