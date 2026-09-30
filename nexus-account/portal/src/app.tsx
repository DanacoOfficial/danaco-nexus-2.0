import { Spinner, ToastProvider } from '@nexus/react';
import type { ReactNode } from 'react';
import { Navigate, Route, Routes } from 'react-router';
import { I18nProvider, useI18n, type Locale } from './i18n.tsx';
import { SessionProvider, useSession } from './session.tsx';
import type { Api } from './api.ts';
import { LoginPage } from './pages/auth/login.tsx';
import { MfaPage } from './pages/auth/mfa.tsx';
import { RegisterPage } from './pages/auth/register.tsx';
import {
  ForgotPasswordPage,
  OAuthCompletePage,
  ResetPasswordPage,
  VerifyEmailPage,
} from './pages/auth/token-pages.tsx';
import { AccountLayout } from './pages/account/layout.tsx';
import { ProfilePage } from './pages/account/profile.tsx';
import { SecurityPage } from './pages/account/security.tsx';
import { SessionsPage } from './pages/account/sessions.tsx';
import { SubscriptionPage } from './pages/account/subscription.tsx';
import { PrivacyPage } from './pages/account/privacy.tsx';
import { OrganizationPage, OrganizationsPage } from './pages/account/organizations.tsx';
import { FamilyAcceptPage, FamilyPage } from './pages/account/family.tsx';

function Restoring() {
  const { t } = useI18n();
  return (
    <div className="flex min-h-dvh items-center justify-center">
      <Spinner label={t.common.loading} />
    </div>
  );
}

function RequireSession({ children }: { children: ReactNode }) {
  const { status } = useSession();
  if (status === 'restoring') return <Restoring />;
  if (status === 'anonymous') return <Navigate to="/login" replace />;
  return children;
}

function AnonymousOnly({ children }: { children: ReactNode }) {
  const { status } = useSession();
  if (status === 'restoring') return <Restoring />;
  if (status === 'authenticated') return <Navigate to="/" replace />;
  return children;
}

export function PortalRoutes() {
  return (
    <Routes>
      <Route
        path="/login"
        element={
          <AnonymousOnly>
            <LoginPage />
          </AnonymousOnly>
        }
      />
      <Route
        path="/mfa"
        element={
          <AnonymousOnly>
            <MfaPage />
          </AnonymousOnly>
        }
      />
      <Route
        path="/register"
        element={
          <AnonymousOnly>
            <RegisterPage />
          </AnonymousOnly>
        }
      />
      <Route
        path="/forgot-password"
        element={
          <AnonymousOnly>
            <ForgotPasswordPage />
          </AnonymousOnly>
        }
      />
      <Route path="/verify-email" element={<VerifyEmailPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />
      <Route path="/oauth/complete" element={<OAuthCompletePage />} />
      <Route path="/family/accept" element={<FamilyAcceptPage />} />
      <Route
        element={
          <RequireSession>
            <AccountLayout />
          </RequireSession>
        }
      >
        <Route index element={<ProfilePage />} />
        <Route path="security" element={<SecurityPage />} />
        <Route path="sessions" element={<SessionsPage />} />
        <Route path="subscription" element={<SubscriptionPage />} />
        <Route path="privacy" element={<PrivacyPage />} />
        <Route path="organizations" element={<OrganizationsPage />} />
        <Route path="organizations/:id" element={<OrganizationPage />} />
        <Route path="family" element={<FamilyPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export function Portal({ api, locale }: { api?: Api; locale?: Locale }) {
  return (
    <I18nProvider {...(locale === undefined ? {} : { initial: locale })}>
      <ToastProvider>
        <SessionProvider {...(api === undefined ? {} : { api })}>
          <PortalRoutes />
        </SessionProvider>
      </ToastProvider>
    </I18nProvider>
  );
}
