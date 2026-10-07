import js from '@eslint/js';
import tseslint from 'typescript-eslint';
import { sizeRules } from './eslint.rules.mjs';

export default [
  { ignores: ['**/dist/**', '**/coverage/**', 'apps/browser/**', 'tools/scripts/**'] },
  js.configs.recommended,
  ...tseslint.configs.strict,
  { rules: { 'no-console': 'error', '@typescript-eslint/no-extraneous-class': 'off' } },
  ...sizeRules,
];
