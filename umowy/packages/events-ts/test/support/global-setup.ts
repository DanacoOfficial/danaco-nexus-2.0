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
