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
};
