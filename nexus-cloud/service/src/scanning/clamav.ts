import { Inject, Injectable } from '@nestjs/common';
import { connect } from 'node:net';
import type { Readable } from 'node:stream';
import { APP_CONFIG, type AppConfig } from '../config/config.js';

export type ScanResult = { status: 'clean' } | { status: 'infected'; signature: string };

const CHUNK = 64 * 1024;

/**
 * Klient clamd (protokół `zINSTREAM`): treść przesyłana porcjami z 4-bajtową długością, zakończona
 * porcją zerową. Odpowiedź `stream: OK` albo `stream: <sygnatura> FOUND`.
 */
@Injectable()
export class ClamAvScanner {
  constructor(@Inject(APP_CONFIG) private readonly config: AppConfig) {}

  scan(content: Readable): Promise<ScanResult> {
    return new Promise((resolve, reject) => {
      const socket = connect({ host: this.config.CLAMAV_HOST, port: this.config.CLAMAV_PORT });
      let reply = '';
      socket.setTimeout(120_000, () => socket.destroy(new Error('Przekroczono czas skanowania')));
      socket.on('error', reject);
      socket.on('data', (chunk: Buffer) => (reply += chunk.toString('utf8')));
      socket.on('end', () => {
        const message = reply.replace(/\0/g, '').trim();
        const found = /^stream: (.+) FOUND$/.exec(message);
        if (message === 'stream: OK') resolve({ status: 'clean' });
        else if (found?.[1] !== undefined) resolve({ status: 'infected', signature: found[1] });
        else reject(new Error(`Nieoczekiwana odpowiedź clamd: ${message}`));
      });
      socket.on('connect', () => {
        socket.write('zINSTREAM\0');
        content.on('data', (data: Buffer) => {
          for (let offset = 0; offset < data.length; offset += CHUNK) {
            const part = data.subarray(offset, offset + CHUNK);
            const length = Buffer.alloc(4);
            length.writeUInt32BE(part.length);
            socket.write(Buffer.concat([length, part]));
          }
        });
        content.on('end', () => socket.write(Buffer.alloc(4)));
        content.on('error', (error) => socket.destroy(error));
      });
    });
  }
}
