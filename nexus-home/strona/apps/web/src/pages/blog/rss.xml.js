import { rssFeed } from "../../lib/feeds.js";

export const GET = () => new Response(rssFeed(), { headers: { "Content-Type": "application/rss+xml; charset=utf-8" } });
