import tseslint from "typescript-eslint";
import { sizeRules } from "./eslint.rules.mjs";

export default [{ ignores: ["**/dist/"] }, { rules: { "no-unused-vars": "error" } }, ...tseslint.configs.recommended, ...sizeRules];
