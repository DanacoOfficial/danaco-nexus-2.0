// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/data-schema.mjs
// Responsibility:   Implements data-schema.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import Ajv2020 from "ajv/dist/2020.js";
import { agentToolsPath, agentToolsSchemaPath, productsPath, readJson, schemaPath } from "./shared.mjs";

const ajv = new Ajv2020({ allErrors: true, strict: true });
const targets = [
  { name: "products.json", schema: schemaPath, data: productsPath },
  { name: "agent-tools.json", schema: agentToolsSchemaPath, data: agentToolsPath },
];

let failures = 0;
for (const target of targets) {
  const validate = ajv.compile(readJson(target.schema));
  if (validate(readJson(target.data))) {
    console.log(`data-schema: ${target.name} zgodny ze schematem, 0 błędów`);
    continue;
  }
  for (const error of validate.errors) {
    console.error(`data-schema: ${target.name} ${error.instancePath || "/"} ${error.message} ${JSON.stringify(error.params)}`);
  }
  failures += validate.errors.length;
}
if (failures) {
  console.error(`data-schema: ${failures} błędów`);
  process.exit(1);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
