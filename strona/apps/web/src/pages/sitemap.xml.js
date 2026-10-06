import { sitemapXml } from "../lib/channels.js";

export const GET = () => new Response(sitemapXml(), { headers: { "Content-Type": "application/xml; charset=utf-8" } });
