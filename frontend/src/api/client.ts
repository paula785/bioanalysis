import createClient from 'openapi-fetch';
import type { paths } from './schema';
import type { Schema } from '../domain';

const client = createClient<paths>({
  baseUrl: '',
  fetch: (request) =>
    fetch(request, { signal: AbortSignal.any([request.signal, AbortSignal.timeout(120000)]) }),
});
export class ApiFailure extends Error {
  constructor(
    message: string,
    public code = 'request_failed',
    public requestId?: string,
  ) {
    super(message);
  }
}
async function unwrap<T>(
  operation: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  let result;
  try {
    result = await operation;
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw error;
    }
    throw new ApiFailure(
      'Unable to reach the local server, or the request timed out. Your inputs are preserved.',
    );
  }
  if (!result.response.ok || result.data === undefined) {
    const error = result.error as
      | { message?: string; code?: string; request_id?: string }
      | undefined;
    throw new ApiFailure(
      error?.message || `Request failed (${result.response.status}).`,
      error?.code,
      error?.request_id,
    );
  }
  return result.data;
}
export const api = {
  readiness: () => unwrap(client.GET('/api/readiness')),
  examples: () => unwrap(client.GET('/api/examples')),
  card: () => unwrap(client.GET('/api/model-card')),
  genes: () => unwrap(client.GET('/api/genes')),
  validate: (body: Schema['ValidateRequest'], signal?: AbortSignal) =>
    unwrap(client.POST('/api/validate', { body, signal })),
  classify: (body: Schema['ClassifyRequest'], signal?: AbortSignal) =>
    unwrap(client.POST('/api/classify', { body, signal })),
  mutation: (body: Schema['MutationRequest'], signal?: AbortSignal) =>
    unwrap(client.POST('/api/mutation', { body, signal })),
  generate: (body: Schema['GenerateRequest'], signal?: AbortSignal) =>
    unwrap(client.POST('/api/generate', { body, signal })),
  amr: (body: Schema['AmrRequest'], signal?: AbortSignal) =>
    unwrap(client.POST('/api/amr', { body, signal })),
  vcf: (vcf_text: string, signal?: AbortSignal) =>
    unwrap(client.POST('/api/vcf/batch', { body: { vcf_text }, signal })),
  resolve: (identifier: string, signal: AbortSignal) =>
    unwrap(client.POST('/api/resolve/variant', { body: { identifier }, signal })),
  scan: (body: Schema['ScanRequest'], signal?: AbortSignal) =>
    unwrap(client.POST('/api/scan', { body, signal })),
  chatStatus: () => unwrap(client.GET('/api/chat/status')),
  chat: (body: Schema['ChatRequest'], signal?: AbortSignal) =>
    unwrap(client.POST('/api/chat', { body, signal })),
  chatStream: async (
    body: Schema['ChatRequest'],
    handlers: {
      onMeta?: (meta: {
        model: string;
        citations: Schema['ChatCitation'][];
        used_context: boolean;
      }) => void;
      onDelta: (text: string) => void;
      onDone?: () => void;
    },
    signal?: AbortSignal,
  ): Promise<void> => {
    const combinedSignal = signal
      ? AbortSignal.any([signal, AbortSignal.timeout(120000)])
      : AbortSignal.timeout(120000);
    let response: Response;
    try {
      response = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
        body: JSON.stringify(body),
        signal: combinedSignal,
      });
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') {
        throw error;
      }
      throw new ApiFailure(
        'Unable to reach the local server, or the request timed out. Your message is preserved.',
      );
    }
    if (!response.ok || !response.body) {
      let parsed: { message?: string; code?: string; request_id?: string } | undefined;
      try {
        parsed = (await response.json()) as typeof parsed;
      } catch {
        parsed = undefined;
      }
      throw new ApiFailure(
        parsed?.message || `Chat request failed (${response.status}).`,
        parsed?.code || 'chat_failed',
        parsed?.request_id,
      );
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    const processBlock = (block: string) => {
      if (!block.trim()) return;
      let eventType = 'message';
      const dataLines: string[] = [];
      for (const rawLine of block.split(/\r?\n/)) {
        if (rawLine.startsWith('event:')) {
          eventType = rawLine.slice(6).trim();
        } else if (rawLine.startsWith('data:')) {
          dataLines.push(rawLine.slice(5).trim());
        }
      }
      if (dataLines.length === 0) return;
      const payloadText = dataLines.join('\n');
      let payload: Record<string, unknown>;
      try {
        payload = JSON.parse(payloadText) as Record<string, unknown>;
      } catch {
        return;
      }
      if (eventType === 'meta') {
        handlers.onMeta?.({
          model: String(payload.model || ''),
          citations: Array.isArray(payload.citations)
            ? (payload.citations as Schema['ChatCitation'][])
            : [],
          used_context: Boolean(payload.used_context),
        });
      } else if (eventType === 'delta') {
        if (typeof payload.content === 'string' && payload.content) {
          handlers.onDelta(payload.content);
        }
      } else if (eventType === 'error') {
        throw new ApiFailure(
          String(payload.message || 'AI streaming failed.'),
          String(payload.code || 'ai_upstream_error'),
        );
      } else if (eventType === 'done') {
        handlers.onDone?.();
      }
    };

    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const parts = buffer.split(/\r?\n\r?\n/);
        buffer = parts.pop() ?? '';
        for (const part of parts) {
          processBlock(part);
        }
      }
      buffer += decoder.decode();
      if (buffer.trim()) {
        processBlock(buffer);
      }
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') {
        throw error;
      }
      if (error instanceof ApiFailure) {
        throw error;
      }
      throw new ApiFailure('AI stream was interrupted before completion.');
    }
  },
};
