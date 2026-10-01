import type { DetailedHTMLProps, HTMLAttributes } from 'react';

type CustomElementProps = DetailedHTMLProps<HTMLAttributes<HTMLElement>, HTMLElement> &
  Record<string, unknown>;

declare module 'react' {
  namespace JSX {
    interface IntrinsicElements {
      'nx-button': CustomElementProps;
      'nx-text-field': CustomElementProps;
      'nx-switch': CustomElementProps;
      'nx-checkbox': CustomElementProps;
    }
  }
}
