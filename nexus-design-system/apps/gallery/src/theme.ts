import tokensCss from '@nexus/tokens/css/tokens.css?inline';
import './page.css';

export function applyTheme(): void {
  const style = document.createElement('style');
  style.textContent = tokensCss;
  document.head.prepend(style);
  const theme = new URLSearchParams(location.search).get('theme') ?? 'light';
  document.documentElement.dataset.theme = theme;
}
