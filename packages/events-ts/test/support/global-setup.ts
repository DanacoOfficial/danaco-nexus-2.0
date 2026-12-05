// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/support/global-setup.ts
// Responsibility:   Implements global-setup.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { TestProject } from "vitest/node";
import { type ClusterInfo, INITDB, PG_CTL, startCluster, stopCluster } from "./postgres-cluster.js";

declare module "vitest" {
  export interface ProvidedContext {
    postgresCluster: ClusterInfo | null;
  }
}

export default async function setup(project: TestProject): Promise<() => void> {
  if (INITDB === "" || PG_CTL === "") {
    project.provide("postgresCluster", null);
    return () => undefined;
  }
  const cluster = await startCluster();
  project.provide("postgresCluster", cluster);
  return () => stopCluster(cluster);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
