import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router';
import '@nexus/tokens/css/tokens.css';
import '@nexus/react/styles.css';
import './app.css';
import { Portal } from './app.tsx';

const root = document.getElementById('root');
if (root === null) throw new Error('Brak elementu #root');
createRoot(root).render(
  <StrictMode>
    <BrowserRouter>
      <Portal />
    </BrowserRouter>
  </StrictMode>,
);
