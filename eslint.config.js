import js from '@eslint/js';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  {
    ignores: [
      '**/dist/**',
      '**/coverage/**',
      'apps/browser/**',
      'tools/scripts/**',
      'apps/sync-server/src/sync/protocol/generated/**',
    ],
  },
  js.configs.recommended,
  ...tseslint.configs.strict,
  { rules: { 'no-console': 'error', '@typescript-eslint/no-extraneous-class': 'off' } },
);
