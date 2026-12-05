import js from "@eslint/js";
import { fileURLToPath } from "node:url";
import tseslint from "typescript-eslint";
import { sizeRules } from "./eslint.rules.mjs";

export default tseslint.config(
  { ignores: ["**/dist/", "coverage/", "packages/design-shell/src/theme-boot.js"] },
  js.configs.recommended,
  ...tseslint.configs.strictTypeChecked,
  {
    languageOptions: {
      parserOptions: { projectService: true, tsconfigRootDir: fileURLToPath(new URL("../..", import.meta.url)) },
    },
  },
  { files: ["**/*.mjs"], ...tseslint.configs.disableTypeChecked },
  ...sizeRules,
);
