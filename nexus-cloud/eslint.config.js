import js from '@eslint/js';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  { ignores: ['**/dist/**', '**/coverage/**', 'packages/api-client/src/schema.ts'] },
  js.configs.recommended,
  ...tseslint.configs.strict,
  { rules: { 'no-console': 'error', '@typescript-eslint/no-extraneous-class': 'off' } },
);
