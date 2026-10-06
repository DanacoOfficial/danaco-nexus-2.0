import { Inject, Injectable } from '@nestjs/common';
import nodemailer, { type Transporter } from 'nodemailer';
import { APP_CONFIG, type AppConfig } from '../config/config.js';

export type MailTemplate =
  'verify_email' | 'reset_password' | 'deletion_scheduled' | 'export_ready' | 'family_invitation';

interface TemplateText {
  subject: string;
  body: (link: string) => string;
}

const TEMPLATES: Record<'pl' | 'en', Record<MailTemplate, TemplateText>> = {
  pl: {
    verify_email: {
      subject: 'Potwierdź adres e-mail — Nexus One',
      body: (link) =>
        `Potwierdź adres e-mail konta Nexus, otwierając link (ważny 24 godziny):\n\n${link}\n\nJeśli to nie Ty zakładałeś konto, zignoruj tę wiadomość.`,
    },
    reset_password: {
      subject: 'Reset hasła — Nexus One',
      body: (link) =>
        `Ustaw nowe hasło, otwierając link (ważny 1 godzinę):\n\n${link}\n\nJeśli nie prosiłeś o reset, zignoruj tę wiadomość — hasło się nie zmieni.`,
    },
    deletion_scheduled: {
      subject: 'Konto zostanie usunięte — Nexus One',
      body: (link) =>
        `Zaplanowano usunięcie konta za 30 dni. Aby anulować, zaloguj się:\n\n${link}`,
    },
    export_ready: {
      subject: 'Kopia Twoich danych jest gotowa — Nexus One',
      body: (link) =>
        `Archiwum danych konta można pobrać przez 7 dni po zalogowaniu:\n\n${link}\n\nJeśli to nie Ty zamawiałeś kopię, zmień hasło i sprawdź aktywne sesje.`,
    },
    family_invitation: {
      subject: 'Zaproszenie do rodziny — Nexus One',
      body: (link) =>
        `Zaproszono Cię do rodziny w Nexus One. Zaloguj się kontem Nexus na ten adres e-mail i przyjmij zaproszenie (ważne 7 dni):\n\n${link}\n\nJeśli nie spodziewasz się zaproszenia, zignoruj tę wiadomość.`,
    },
  },
  en: {
    verify_email: {
      subject: 'Confirm your email — Nexus One',
      body: (link) =>
        `Confirm your Nexus account email by opening this link (valid for 24 hours):\n\n${link}\n\nIf you did not create an account, ignore this message.`,
    },
    reset_password: {
      subject: 'Password reset — Nexus One',
      body: (link) =>
        `Set a new password by opening this link (valid for 1 hour):\n\n${link}\n\nIf you did not request a reset, ignore this message — your password stays the same.`,
    },
    deletion_scheduled: {
      subject: 'Your account will be deleted — Nexus One',
      body: (link) =>
        `Your account is scheduled for deletion in 30 days. To cancel, sign in:\n\n${link}`,
    },
    export_ready: {
      subject: 'Your data export is ready — Nexus One',
      body: (link) =>
        `Your account data archive can be downloaded for 7 days after signing in:\n\n${link}\n\nIf you did not request it, change your password and review active sessions.`,
    },
    family_invitation: {
      subject: 'Family invitation — Nexus One',
      body: (link) =>
        `You have been invited to a family in Nexus One. Sign in with the Nexus account for this email address and accept the invitation (valid for 7 days):\n\n${link}\n\nIf you were not expecting it, ignore this message.`,
    },
  },
};

export const MAIL_TRANSPORT = Symbol('MAIL_TRANSPORT');

export function createMailTransport(config: AppConfig): Transporter {
  return nodemailer.createTransport(config.SMTP_URL);
}

@Injectable()
export class MailService {
  constructor(
    @Inject(MAIL_TRANSPORT) private readonly transport: Transporter,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
  ) {}

  async send(to: string, template: MailTemplate, locale: string, link: string): Promise<void> {
    const text = TEMPLATES[locale === 'en' ? 'en' : 'pl'][template];
    await this.transport.sendMail({
      from: this.config.MAIL_FROM,
      to,
      subject: text.subject,
      text: text.body(link),
    });
  }
}
