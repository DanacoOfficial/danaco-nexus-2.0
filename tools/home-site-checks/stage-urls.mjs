import { join } from "node:path";
import { option, readJson, root } from "./shared.mjs";

/** Adresy wariantu z urls.<stage>.json; wariant wskazuje `--stage` (domyślnie production). */
export const stage = option("stage", process.env.SITE_STAGE ?? "production");
export const urls = readJson(join(root, `apps/home-site/src/data/urls.${stage}.json`));
