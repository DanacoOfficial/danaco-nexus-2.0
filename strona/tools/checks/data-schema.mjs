import Ajv2020 from "ajv/dist/2020.js";
import { productsPath, schemaPath, readJson } from "./shared.mjs";

const ajv = new Ajv2020({ allErrors: true, strict: true });
const validate = ajv.compile(readJson(schemaPath));

if (validate(readJson(productsPath))) {
  console.log("data-schema: products.json zgodny ze schematem, 0 błędów");
} else {
  for (const error of validate.errors) {
    console.error(`data-schema: ${error.instancePath || "/"} ${error.message} ${JSON.stringify(error.params)}`);
  }
  console.error(`data-schema: ${validate.errors.length} błędów`);
  process.exit(1);
}
