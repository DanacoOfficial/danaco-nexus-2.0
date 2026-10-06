import production from "../data/urls.production.json" with { type: "json" };
import staging from "../data/urls.staging.json" with { type: "json" };

const STAGES = { production, staging };

/** Wartości z urls.<stage>.json dla budowy wybranej zmienną SITE_STAGE (domyślnie production). */
export const urls = STAGES[process.env.SITE_STAGE ?? "production"];
export const SITE_URL = urls.site.replace(/\/+$/, "");
