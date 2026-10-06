import js from '@eslint/js';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  {
    ignores: [
      '**/dist/**',
      '**/coverage/**',
      'apps/browser/**',
      'tools/scripts/**',
    ],
  },
  js.configs.recommended,
  ...tseslint.configs.strict,
  { rules: { 'no-console': 'error', '@typescript-eslint/no-extraneous-class': 'off' } },
  {
    // Rozmiar kodu według zał. A.13 architektury Nexusa: plik do 400 linii, funkcja do 60, złożoność do 10.
    files: ['apps/*/src/**/*.ts'],
    rules: {
      'max-lines': ['error', { max: 400, skipBlankLines: false, skipComments: false }],
      'max-lines-per-function': ['error', { max: 60, skipBlankLines: false, skipComments: false }],
      complexity: ['error', 10],
    },
  },
);
