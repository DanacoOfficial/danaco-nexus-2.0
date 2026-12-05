// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-client-ts/scripts/schema-source.ts
// Responsibility:   Implements schema-source.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import openapiTS, { astToString } from "openapi-typescript";

const specificationPath = fileURLToPath(
  new URL("../spec/billing-client.openapi.json", import.meta.url),
);

/** Nagłówek producenta, który nosi każdy plik repozytorium, także wygenerowany. */
const GENERATED_FILE_HEADER = `// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
// @generated przez openapi-typescript ze specyfikacji spec/billing-client.openapi.json.
`;

export async function generateSchema() {
  const specification = JSON.parse(readFileSync(specificationPath, "utf8")) as Record<
    string,
    unknown
  >;
  const ast = await openapiTS(specification as never);
  return `${GENERATED_FILE_HEADER}${astToString(ast)}`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
