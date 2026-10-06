import { searchIndex } from "../../lib/search-index.js";

export const GET = () => new Response(JSON.stringify(searchIndex()), { headers: { "Content-Type": "application/json; charset=utf-8" } });
