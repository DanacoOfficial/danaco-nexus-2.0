import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import openapiTS, { astToString } from "openapi-typescript";

const specificationPath = fileURLToPath(
  new URL("../spec/billing-client.openapi.json", import.meta.url),
);

export async function generateSchema() {
  const specification = JSON.parse(readFileSync(specificationPath, "utf8")) as Record<
    string,
    unknown
  >;
  const ast = await openapiTS(specification as never);
  return astToString(ast);
}
