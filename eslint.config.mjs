import tseslint from "typescript-eslint";
import { sizeRules } from "./eslint.rules.mjs";

export default [{ rules: { "no-unused-vars": "error" } }, ...tseslint.configs.recommended, ...sizeRules];
