import { spawnSync } from "node:child_process";
import { distDirectory, finish } from "./shared.mjs";

const result = spawnSync("vnu", ["--skip-non-html", "--errors-only", distDirectory()], { encoding: "utf8" });
if (result.error) finish("html", [`nie można uruchomić vnu: ${result.error.message}`], "");
const output = `${result.stdout}${result.stderr}`.trim();
finish("html", result.status === 0 ? [] : output.split("\n").filter(Boolean), "Nu Html Checker: 0 błędów");
