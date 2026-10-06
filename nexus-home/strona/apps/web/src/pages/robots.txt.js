import { robotsTxt } from "../lib/channels.js";

export const GET = () => new Response(robotsTxt(), { headers: { "Content-Type": "text/plain; charset=utf-8" } });
