import js from "@eslint/js";
import tseslint from "typescript-eslint";
import { sizeRules } from "./eslint.rules.mjs";

export default tseslint.config(
  { ignores: ["**/dist/", "coverage/", "packages/shell/src/theme-boot.js"] },
  js.configs.recommended,
  ...tseslint.configs.strictTypeChecked,
  {
    languageOptions: {
      parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname },
    },
  },
  { files: ["**/*.mjs"], ...tseslint.configs.disableTypeChecked },
  ...sizeRules,
);
