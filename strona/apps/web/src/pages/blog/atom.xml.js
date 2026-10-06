import { atomFeed } from "../../lib/feeds.js";

export const GET = () => new Response(atomFeed(), { headers: { "Content-Type": "application/atom+xml; charset=utf-8" } });
