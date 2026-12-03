import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { api, ApiFailure } from './api/client';
import {
  applyMutationSliceOffset,
  chunkForAmr,
  chunkVcfRecords,
  defaultLimits,
  draftFingerprint,
  emptyDraft,
  invalidPositions,
  mergeAmrChunks,
  mergeVcfBatches,
  normalize,
  sliceForClassification,
  sliceForMutation,
  type Draft,
  type Module,
  type Results,
  type Schema,
} from './domain';

export interface RunProgress {
  current: number;
  total: number;
  label: string;
}

export interface RunState {
  status: 'idle' | 'validating' | 'running' | 'success' | 'error' | 'unavailable';
  data?: Results;
  fingerprint?: string;
  snapshot?: Draft;
  progress?: RunProgress;
  error?: string;
  requestId?: string;
  completed?: string;
}

export interface ChatUiMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  citations?: Schema['ChatCitation'][];
  model?: string;
  usedContext?: boolean;
  createdAt: string;
  streaming?: boolean;
  error?: string;
}
type State = ReturnType<typeof useStudioState>;
const Context = createContext<State | null>(null);
const initialDrafts = () =>
  Object.fromEntries(
    ['classifier', 'mutation', 'generator', 'amr', 'vcf'].map((key) => [key, emptyDraft()]),
  ) as Record<Module, Draft>;
const initialRuns = () =>
  Object.fromEntries(
    ['classifier', 'mutation', 'generator', 'amr', 'vcf'].map((key) => [key, { status: 'idle' }]),
  ) as Record<Module, RunState>;

function useStudioState() {
  const [drafts, setDrafts] = useState(initialDrafts);
  const [runs, setRuns] = useState(initialRuns);
  const [readiness, setReadiness] = useState<Schema['ReadinessResponse']>();
  const [examples, setExamples] = useState<Schema['ExamplesResponse']>();
  const [connectionError, setConnectionError] = useState('');
  const [resolved, setResolved] = useState<Schema['ResolveVariantResponse']>();
  const [resolving, setResolving] = useState(false);
  const [resolveMessage, setResolveMessage] = useState('');
  const pendingResolution = useRef<AbortController | undefined>(undefined);
  const activeRuns = useRef(new Set<Module>());
  const activeControllers = useRef<Partial<Record<Module, AbortController>>>({});
  const [explorer, setExplorer] = useState<{
    symbol: string;
    window: number;
    stride: number;
    result?: Schema['ScanResponse'];
    resultKey?: string;
    selected: number;
  }>({ symbol: 'HBB', window: 300, stride: 50, selected: 0 });
  const [chatMessages, setChatMessages] = useState<ChatUiMessage[]>([]);
  const [chatOpen, setChatOpen] = useState(false);
  const [chatIncludeContext, setChatIncludeContext] = useState(true);
  const clearChat = useCallback(() => {
    setChatMessages([]);
  }, []);
  async function refresh() {
    try {
      const [ready, presets] = await Promise.all([api.readiness(), api.examples()]);
      setReadiness(ready);
      setExamples(presets);
      setConnectionError('');
    } catch (error) {
      setConnectionError(error instanceof Error ? error.message : 'Local API unavailable.');
    }
  }
  useEffect(() => {
    void refresh();
  }, []);
  const cancelResolution = useCallback(() => {
    pendingResolution.current?.abort();
    pendingResolution.current = undefined;
    setResolving(false);
  }, []);
  function update(module: Module, patch: Partial<Draft>) {
    setDrafts((previous) => ({ ...previous, [module]: { ...previous[module], ...patch } }));
    if (
      module === 'mutation' &&
      ('query' in patch ||
        'sequence' in patch ||
        'position' in patch ||
        'alt' in patch ||
        'coding' in patch ||
        'cdsStart' in patch)
    ) {
      cancelResolution();
      setResolved(undefined);
      setResolveMessage('');
    }
  }
  async function resolve(query: string) {
    const identifier = query.trim();
    if (!identifier || pendingResolution.current) return;
    const request = new AbortController();
    pendingResolution.current = request;
    setResolving(true);
    setResolveMessage('');
    setResolved(undefined);
    try {
      const record = await api.resolve(identifier, request.signal);
      if (pendingResolution.current !== request) return;
      if (
        !record.is_resolved ||
        !record.supports_snv ||
        !record.flanking_sequence ||
        !record.target_position_in_seq ||
        !record.alt_base
      ) {
        setResolveMessage(
          record.message || 'This record has no supported SNV context. Your inputs were preserved.',
        );
        return;
      }
      pendingResolution.current = undefined;
      update('mutation', {
        sequence: record.flanking_sequence,
        position: record.target_position_in_seq,
        alt: record.alt_base,
        coding: false,
        cdsStart: record.cds_start || 1,
      });
      setResolved(record);
    } catch (error) {
      if (pendingResolution.current === request)
        setResolveMessage(error instanceof Error ? error.message : 'Variant resolution failed.');
    } finally {
      if (pendingResolution.current === request) cancelResolution();
    }
  }
  const cancelRun = useCallback((module: Module) => {
    activeControllers.current[module]?.abort();
  }, []);
  function setRun(module: Module, patch: Partial<RunState>) {
    setRuns((previous) => ({ ...previous, [module]: { ...previous[module], ...patch } }));
  }
  async function run(module: Module) {
    if (activeRuns.current.has(module)) return;
    activeRuns.current.add(module);
    const controller = new AbortController();
    activeControllers.current[module] = controller;
    const draft = drafts[module];
    const snapshot = { ...draft };
    const fingerprint = draftFingerprint(draft);
    const limits = { ...defaultLimits, ...readiness?.limits };
    const normalizedSeq =
      module === 'generator' || module === 'vcf' ? '' : normalize(draft.sequence);
    setRun(module, {
      status: 'validating',
      error: undefined,
      requestId: undefined,
      progress: undefined,
    });
    try {
      const maxMut = draft.foundation ? limits.foundation_compare : limits.mutation;
      const classifySlice =
        module === 'classifier'
          ? sliceForClassification(normalizedSeq, draft.windowStart || 1, limits.classify)
          : undefined;
      const mutationSlice =
        module === 'mutation'
          ? sliceForMutation(normalizedSeq, draft.position, draft.cdsStart, maxMut)
          : undefined;
      const amrChunks = module === 'amr' ? chunkForAmr(normalizedSeq, limits.amr) : [];

      if (module !== 'generator' && module !== 'vcf') {
        if (invalidPositions(draft.sequence).length > 0) {
          throw new ApiFailure('Review invalid bases; positions are 1-based.');
        }
        if (/^N+$/.test(normalizedSeq)) {
          throw new ApiFailure('The sequence contains only unknown bases.');
        }
        const validationSequence =
          module === 'classifier'
            ? classifySlice?.sequence || normalizedSeq.slice(0, limits.classify)
            : module === 'mutation'
              ? mutationSlice?.sequence || normalizedSeq.slice(0, limits.mutation)
              : amrChunks.find((chunk) => !/^N+$/.test(chunk.sequence))?.sequence ||
                normalizedSeq.slice(0, limits.classify);
        const validation = await api.validate(
          {
            sequence: validationSequence,
            operation: module === 'classifier' ? 'classify' : module,
          },
          controller.signal,
        );
        if (validation.analysis_eligible === false || !validation.is_valid)
          throw new ApiFailure(validation.analysis_message || validation.message);
      }
      setRun(module, { status: 'running', progress: undefined });
      let data: Results;
      switch (module) {
        case 'classifier': {
          if (normalizedSeq.length > limits.classify && classifySlice) {
            const response = await api.classify(
              {
                sequence: classifySlice.sequence,
                compute_saliency: true,
              },
              controller.signal,
            );
            data = {
              ...response,
              warnings: [
                ...(response.warnings || []),
                `Analyzed window: bases ${classifySlice.start.toLocaleString()}–${classifySlice.end.toLocaleString()} of ${normalizedSeq.length.toLocaleString()} bp (coordinates below are within this window).`,
              ],
            };
          } else {
            data = await api.classify(
              { sequence: normalizedSeq, compute_saliency: true },
              controller.signal,
            );
          }
          break;
        }
        case 'mutation': {
          const slice = mutationSlice!;
          const response = await api.mutation(
            {
              reference_sequence: slice.sequence,
              position: slice.position,
              alternate_base: draft.alt,
              sequence_context: draft.coding ? 'coding' : 'unspecified',
              cds_start: Math.min(slice.cdsStart, slice.sequence.length),
              use_foundation: draft.foundation,
            },
            controller.signal,
          );
          data = applyMutationSliceOffset(response, slice, normalizedSeq.length);
          break;
        }
        case 'generator':
          data = await api.generate(
            {
              count: draft.count,
              length: draft.length,
              seed_kmer: draft.seed || null,
            },
            controller.signal,
          );
          break;
        case 'amr': {
          if (amrChunks.length <= 1) {
            data = await api.amr(
              {
                sequence: normalizedSeq,
                min_identity: draft.identity,
                check_reverse_strand: draft.reverse,
              },
              controller.signal,
            );
            break;
          }
          const chunkResults: { res: Schema['AmrResponse']; offset: number; length: number }[] = [];
          for (let i = 0; i < amrChunks.length; i += 1) {
            if (controller.signal.aborted) {
              throw new DOMException('Aborted', 'AbortError');
            }
            const chunk = amrChunks[i];
            if (/^N+$/.test(chunk.sequence)) continue;
            setRun(module, {
              progress: {
                current: i + 1,
                total: amrChunks.length,
                label: `Scanning chunk ${i + 1} of ${amrChunks.length}…`,
              },
            });
            const res = await api.amr(
              {
                sequence: chunk.sequence,
                min_identity: draft.identity,
                check_reverse_strand: draft.reverse,
              },
              controller.signal,
            );
            chunkResults.push({ res, offset: chunk.offset, length: chunk.sequence.length });
          }
          data = mergeAmrChunks(chunkResults, normalizedSeq.length);
          break;
        }
        case 'vcf': {
          const batches = chunkVcfRecords(draft.sequence, limits);
          if (batches.length === 0) {
            throw new ApiFailure(
              'No variant records found. Include at least one eight-column VCF record.',
            );
          }
          const responses: Schema['VcfBatchResponse'][] = [];
          for (let i = 0; i < batches.length; i += 1) {
            if (controller.signal.aborted) {
              throw new DOMException('Aborted', 'AbortError');
            }
            if (batches.length > 1) {
              setRun(module, {
                progress: {
                  current: i + 1,
                  total: batches.length,
                  label: `Inspecting batch ${i + 1} of ${batches.length}…`,
                },
              });
            }
            responses.push(await api.vcf(batches[i].batchText, controller.signal));
          }
          data = mergeVcfBatches(
            responses,
            batches.map((b) => b.lineNumbers),
          );
          break;
        }
      }
      setRun(module, {
        status: 'success',
        data,
        fingerprint,
        snapshot,
        progress: undefined,
        completed: new Date().toISOString(),
      });
      void api
        .readiness()
        .then(setReadiness)
        .catch(() => {});
    } catch (error) {
      if (
        controller.signal.aborted ||
        (error instanceof DOMException && error.name === 'AbortError')
      ) {
        setRuns((previous) => ({
          ...previous,
          [module]: {
            ...previous[module],
            status: previous[module].data ? 'success' : 'idle',
            progress: undefined,
            error: undefined,
          },
        }));
      } else {
        setRun(module, {
          status:
            error instanceof ApiFailure && error.code === 'model_unavailable'
              ? 'unavailable'
              : 'error',
          progress: undefined,
          error: error instanceof Error ? error.message : 'Analysis failed.',
          requestId: error instanceof ApiFailure ? error.requestId : undefined,
        });
      }
    } finally {
      activeRuns.current.delete(module);
      delete activeControllers.current[module];
    }
  }
  return {
    drafts,
    runs,
    readiness,
    examples,
    connectionError,
    refresh,
    update,
    run,
    cancelRun,
    resolved,
    resolving,
    resolveMessage,
    resolve,
    cancelResolution,
    explorer,
    setExplorer,
    chatMessages,
    setChatMessages,
    chatOpen,
    setChatOpen,
    chatIncludeContext,
    setChatIncludeContext,
    clearChat,
  };
}
export function StudioProvider({ children }: { children: ReactNode }) {
  const state = useStudioState();
  return <Context.Provider value={state}>{children}</Context.Provider>;
}
export function useStudio() {
  const state = useContext(Context);
  if (!state) throw new Error('StudioProvider missing');
  return state;
}
