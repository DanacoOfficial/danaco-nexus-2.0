import { Button } from '@nexus/react';
import { NavLink, Outlet, useNavigate } from 'react-router';
import symbolUrl from '@nexus/brand/src/logo/final/symbol.svg?url';
import { useI18n } from '../../i18n.tsx';
import { useSession } from '../../session.tsx';

const SECTIONS = [
  'profile',
  'security',
  'sessions',
  'subscription',
  'privacy',
  'organizations',
  'family',
] as const;

export function AccountLayout() {
  const { t } = useI18n();
  const { signOut } = useSession();
  const navigate = useNavigate();
  return (
    <div className="mx-auto flex min-h-dvh max-w-6xl flex-col gap-6 px-4 py-6 md:flex-row">
      <a className="skip-link" href="#content">
        {t.common.skipToContent}
      </a>
      <header className="flex flex-col gap-6 md:w-60 md:shrink-0">
        <div className="flex items-center gap-3">
          <img src={symbolUrl} alt="" width={32} height={32} />
          <span className="font-semibold">{t.common.appName}</span>
        </div>
        <nav aria-label={t.common.mainNavigation}>
          <ul className="m-0 flex list-none flex-row flex-wrap gap-1 p-0 md:flex-col">
            {SECTIONS.map((section) => (
              <li key={section}>
                <NavLink className="nav-link" to={section === 'profile' ? '/' : `/${section}`} end>
                  {t.nav[section]}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
        <Button
          variant="ghost"
          onClick={() => {
            void signOut().then(() => navigate('/login', { replace: true }));
          }}
        >
          {t.common.signOut}
        </Button>
      </header>
      <main id="content" tabIndex={-1} className="flex min-w-0 flex-1 flex-col gap-8">
        <Outlet />
      </main>
    </div>
  );
}
