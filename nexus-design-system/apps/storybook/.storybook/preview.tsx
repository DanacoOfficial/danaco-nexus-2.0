import type { Preview } from '@storybook/react-vite';
import tokensCss from '@nexus/tokens/css/tokens.css?inline';
import { allComponentCss } from '@nexus/styles';
import { defineNexusElements } from '@nexus/lit';

defineNexusElements();
for (const css of [tokensCss, allComponentCss]) {
  const style = document.createElement('style');
  style.textContent = css;
  document.head.append(style);
}

const preview: Preview = {
  globalTypes: {
    theme: {
      description: 'Motyw Nexus',
      toolbar: {
        title: 'Motyw',
        icon: 'paintbrush',
        items: [
          { value: 'light', title: 'Light' },
          { value: 'dark', title: 'Dark' },
          { value: 'amoled', title: 'AMOLED' },
          { value: 'midnight', title: 'Midnight' },
        ],
        dynamicTitle: true,
      },
    },
  },
  initialGlobals: { theme: 'light' },
  decorators: [
    (Story, context) => {
      document.documentElement.dataset.theme = String(context.globals.theme);
      return (
        <div
          style={{
            padding: 24,
            background: 'var(--nx-bg-canvas)',
            color: 'var(--nx-fg-default)',
            fontFamily: 'var(--nx-font-family-sans)',
          }}
        >
          <Story />
        </div>
      );
    },
  ],
  parameters: {
    a11y: { test: 'error' },
    controls: { expanded: true },
  },
};
export default preview;
