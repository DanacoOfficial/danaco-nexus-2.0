import type { StorybookConfig } from '@storybook/react-vite';
import { resolve } from 'node:path';

const config: StorybookConfig = {
  stories: ['../stories/**/*.mdx', '../stories/**/*.stories.tsx'],
  addons: ['@storybook/addon-docs', '@storybook/addon-a11y'],
  framework: { name: '@storybook/react-vite', options: {} },
  core: { disableTelemetry: true },
  viteFinal(viteConfig) {
    viteConfig.resolve ??= {};
    viteConfig.resolve.alias = {
      ...viteConfig.resolve.alias,
      '@nexus/lit': resolve(import.meta.dirname, '../../../packages/lit/src/index.ts'),
      '@nexus/react': resolve(import.meta.dirname, '../../../packages/react/src/index.ts'),
    };
    return viteConfig;
  },
};
export default config;
