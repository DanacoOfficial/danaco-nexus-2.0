import {
  Body,
  Controller,
  Delete,
  Get,
  HttpCode,
  Param,
  Patch,
  Post,
  Query,
  Req,
  Res,
  UseGuards,
} from '@nestjs/common';
import {
  ApiBearerAuth,
  ApiCreatedResponse,
  ApiNoContentResponse,
  ApiOkResponse,
  ApiProduces,
  ApiTags,
} from '@nestjs/swagger';
import type { FastifyReply, FastifyRequest } from 'fastify';
import { z } from 'zod';
import { AuthGuard, CurrentPrincipal, type Principal } from '../auth/auth.guard.js';
import { PROVIDER_IDS } from '../config/config.js';
import { ChatService, type ChatEvent } from './chat.service.js';

const idParam = z.uuid();
const modelRef = z.string().regex(new RegExp(`^(${PROVIDER_IDS.join('|')}):[\\w.:/-]{1,128}$`));
const conversationSchema = z.object({
  id: z.uuid(),
  title: z.string(),
  model: z.string(),
  systemPrompt: z.string().nullable(),
  createdAt: z.iso.datetime(),
  updatedAt: z.iso.datetime(),
});
const messageSchema = z.object({
  id: z.uuid(),
  role: z.enum(['user', 'assistant', 'system']),
  content: z.string(),
  model: z.string().nullable(),
  inputTokens: z.number().int().nullable(),
  outputTokens: z.number().int().nullable(),
  finishReason: z.string().nullable(),
  createdAt: z.iso.datetime(),
});
const createRequest = z.object({
  title: z.string().trim().min(1).max(200).optional(),
  model: modelRef.optional(),
  systemPrompt: z.string().max(4000).optional(),
});
const updateRequest = z
  .object({
    title: z.string().trim().min(1).max(200).optional(),
    model: modelRef.optional(),
    systemPrompt: z.string().max(4000).nullable().optional(),
  })
  .refine((value) => Object.keys(value).length > 0, 'Podaj co najmniej jedno pole');
const listQuery = z.object({
  cursor: z.string().max(200).optional(),
  limit: z.coerce.number().int().min(1).max(100).default(20),
});
const sendRequest = z
  .object({
    content: z.string().max(32_000).default(''),
    task: z.enum(['chat', 'summarize', 'translate']).default('chat'),
    targetLanguage: z.string().min(2).max(40).optional(),
    context: z
      .object({
        kind: z.enum(['page', 'document']),
        title: z.string().min(1).max(500),
        url: z.url().optional(),
        text: z.string().min(1).max(400_000),
      })
      .optional(),
  })
  .refine((value) => value.content.trim() !== '' || value.context !== undefined, 'Pusta wiadomość')
  .refine(
    (value) => value.task === 'chat' || value.context !== undefined,
    'Zadanie wymaga materiału źródłowego',
  );

@ApiTags('assistant')
@ApiBearerAuth('bearer')
@Controller('v1/assistant/conversations')
@UseGuards(AuthGuard)
export class ChatController {
  constructor(private readonly chat: ChatService) {}

  @Post()
  @ApiCreatedResponse({ standardSchema: conversationSchema })
  create(
    @CurrentPrincipal() principal: Principal,
    @Body({ schema: createRequest }) body: z.infer<typeof createRequest>,
  ) {
    return this.chat.create(principal.userId, body);
  }

  @Get()
  @ApiOkResponse({
    standardSchema: z.object({
      items: z.array(conversationSchema),
      nextCursor: z.string().nullable(),
    }),
  })
  list(
    @CurrentPrincipal() principal: Principal,
    @Query({ schema: listQuery }) query: z.infer<typeof listQuery>,
  ) {
    return this.chat.list(principal.userId, query.cursor, query.limit);
  }

  @Get(':id')
  @ApiOkResponse({
    standardSchema: conversationSchema.extend({ messages: z.array(messageSchema) }),
  })
  get(@CurrentPrincipal() principal: Principal, @Param('id', { schema: idParam }) id: string) {
    return this.chat.get(principal.userId, id);
  }

  @Patch(':id')
  @ApiOkResponse({ standardSchema: conversationSchema })
  update(
    @CurrentPrincipal() principal: Principal,
    @Param('id', { schema: idParam }) id: string,
    @Body({ schema: updateRequest }) body: z.infer<typeof updateRequest>,
  ) {
    return this.chat.update(principal.userId, id, body);
  }

  @Delete(':id')
  @HttpCode(204)
  @ApiNoContentResponse()
  async remove(
    @CurrentPrincipal() principal: Principal,
    @Param('id', { schema: idParam }) id: string,
  ) {
    await this.chat.remove(principal.userId, id);
  }

  /**
   * Wiadomość i odpowiedź jako Server-Sent Events: `start`, `delta` (fragmenty), `done` albo `error`.
   * Zamknięcie połączenia przez klienta przerywa żądanie do dostawcy; odpowiedź częściowa zostaje zapisana.
   */
  @Post(':id/messages')
  @ApiProduces('text/event-stream')
  @ApiOkResponse({ description: 'Strumień zdarzeń SSE: start, delta, done, error' })
  async send(
    @CurrentPrincipal() principal: Principal,
    @Param('id', { schema: idParam }) id: string,
    @Body({ schema: sendRequest }) body: z.infer<typeof sendRequest>,
    @Req() request: FastifyRequest,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    const cancel = new AbortController();
    const events = this.chat.send(principal, id, body, cancel.signal);
    // Pierwsze zdarzenie przed wysłaniem nagłówków: błędy wstępne (rozmowa, limit, dostawca) jako problem+json.
    const raw = reply.raw;
    // Rozłączenie klienta także podczas oczekiwania na pierwszy fragment przerywa żądanie do dostawcy.
    raw.on('close', () => {
      if (!raw.writableFinished) cancel.abort(new Error('Klient zamknął połączenie'));
    });
    const first = await events.next();
    reply.hijack();
    raw.writeHead(200, {
      'content-type': 'text/event-stream; charset=utf-8',
      'cache-control': 'no-store',
      connection: 'keep-alive',
      'x-accel-buffering': 'no',
    });
    const write = (event: ChatEvent) =>
      raw.write(`event: ${event.event}\ndata: ${JSON.stringify(event.data)}\n\n`);
    // Strumień zawsze zaczyna się zdarzeniem (start albo error); po przerwaniu przez klienta nic już nie wysyła.
    write(first.value as ChatEvent);
    for await (const event of events) write(event);
    raw.end();
  }
}
