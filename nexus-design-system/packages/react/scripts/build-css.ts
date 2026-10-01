import { writeFile } from 'node:fs/promises';
import { allComponentCss } from '@nexus/styles';

// Portale ładują jeden arkusz: te same reguły, które @nexus/lit wstrzykuje do shadow DOM.
await writeFile(new URL('../dist/styles.css', import.meta.url), allComponentCss);
