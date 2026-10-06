import { mkdirSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { generateSchema } from "./schema-source.ts";

const output = fileURLToPath(new URL("../src/generated/schema.ts", import.meta.url));
mkdirSync(dirname(output), { recursive: true });
writeFileSync(output, await generateSchema());
