// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/eslint.rules.mjs
// Responsibility:   Implements eslint.rules.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Reguły rozmiaru i granic warstw (zał. A.13); plik zarządzany szkieletem.
// Wtyczki react i boundaries włączają się, gdy repozytorium je zainstaluje.
const SOURCES = ['**/*.{js,jsx,mjs,cjs,ts,tsx}'];
const TESTS = ['**/tests/**', '**/*.{test,spec}.{js,jsx,mjs,cjs,ts,tsx}'];

async function optionalPlugin(name) {
  try {
    const module = await import(name);
    return module.default ?? module;
  } catch {
    return null;
  }
}

const react = await optionalPlugin('eslint-plugin-react');
const boundaries = await optionalPlugin('eslint-plugin-boundaries');

const sizeConfig = {
  files: SOURCES,
  ignores: TESTS,
  rules: {
    'max-lines': ['error', { max: 400 }],
    'max-lines-per-function': ['error', { max: 60 }],
    complexity: ['error', 10],
  },
};

const testConfig = {
  files: TESTS,
  rules: { 'max-lines': ['error', { max: 600 }], complexity: ['error', 10] },
};

const reactConfig = react && {
  files: ['**/*.{jsx,tsx}'],
  ignores: TESTS,
  plugins: { react },
  // eslint-plugin-react 7.37 nie wykrywa wersji pod ESLint 10, więc wersja React stoi wprost.
  settings: { react: { version: '19.3' } },
  rules: { 'react/no-multi-comp': ['error', { ignoreStateless: false }] },
};

const boundariesConfig = boundaries && {
  files: SOURCES,
  plugins: { boundaries },
  settings: {
    'boundaries/elements': [
      { type: 'routes', pattern: '**/routes/**' },
      { type: 'service', pattern: '**/service/**' },
      { type: 'repository', pattern: '**/repository/**' },
    ],
  },
  rules: {
    'boundaries/dependencies': [
      'error',
      {
        default: 'allow',
        rules: [
          { from: { type: 'routes' }, disallow: { to: { type: 'repository' } } },
          { from: { type: 'repository' }, disallow: { to: { type: ['routes', 'service'] } } },
          { from: { type: 'service' }, disallow: { to: { type: 'routes' } } },
        ],
      },
    ],
  },
};

export const sizeRules = [sizeConfig, testConfig, reactConfig, boundariesConfig].filter(Boolean);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
