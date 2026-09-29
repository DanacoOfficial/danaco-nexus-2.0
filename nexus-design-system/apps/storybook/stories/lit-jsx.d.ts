import type { DetailedHTMLProps, HTMLAttributes } from 'react';

type CustomElementProps = DetailedHTMLProps<HTMLAttributes<HTMLElement>, HTMLElement> &
  Record<string, unknown>;

declare module 'react' {
  // eslint-disable-next-line @typescript-eslint/no-namespace
  namespace JSX {
    interface IntrinsicElements {
      'nx-button': CustomElementProps;
      'nx-text-field': CustomElementProps;
      'nx-switch': CustomElementProps;
      'nx-checkbox': CustomElementProps;
    }
  }
}
