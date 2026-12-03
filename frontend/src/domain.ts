import type { components } from './api/schema';
export type Schema = components['schemas'];
export type Module = 'classifier' | 'mutation' | 'generator' | 'amr' | 'vcf';
export type Results =
  | Schema['ClassifyResponse']
  | Schema['MutationResponse']
  | Schema['GenerateResponse']
  | Schema['AmrResponse']
  | Schema['VcfBatchResponse'];
export const modules: {
  id: Module;
  title: string;
  short: string;
  description: string;
  number: string;
}[] = [
  {
    id: 'classifier',
    title: 'Sequence classifier',
    short: 'Classify',
    number: '01',
    description: 'Explore regulatory patterns and the bases that influence a prediction.',
  },
  {
    id: 'mutation',
    title: 'Variant comparison',
    short: 'Compare',
    number: '02',
    description: 'Compare a single-base change with its reference sequence.',
  },
  {
    id: 'generator',
    title: 'Sequence generator',
    short: 'Generate',
    number: '03',
    description: 'Sample synthetic sequences from learned local Markov statistics.',
  },
  {
    id: 'amr',
    title: 'Resistance screening',
    short: 'Screen',
    number: '04',
    description: 'Inspect gene-level similarity and partial reference matches separately.',
  },
  {
    id: 'vcf',
    title: 'VCF inspector',
    short: 'Inspect VCF',
    number: '05',
    description: 'Review variant records with explicit mapping and scoring status.',
  },
];
export interface Draft {
  sequence: string;
  position: number;
  alt: string;
  coding: boolean;
  cdsStart: number;
  windowStart?: number;
  query: string;
  count: number;
  length: number;
  seed: string;
  identity: number;
  reverse: boolean;
  foundation: boolean;
}
export const emptyDraft = (): Draft => ({
  sequence: '',
  position: 20,
  alt: 'T',
  coding: false,
  cdsStart: 1,
  windowStart: 1,
  query: '',
  count: 5,
  length: 300,
  seed: '',
  identity: 70,
  reverse: true,
  foundation: false,
});
export const defaultLimits = {
  classify: 5000,
  mutation: 5000,
  amr: 20000,
  scan: 50000,
  scan_windows: 1000,
  vcf_records: 1000,
  vcf_bytes: 2097152,
  body_bytes: 2097152,
  min_sequence: 20,
  foundation_compare: 1000,
};
export function vcfInputError(value: string, limits: typeof defaultLimits): string {
  const encoder = new TextEncoder();
  if (encoder.encode(value).length > limits.vcf_bytes)
    return 'The VCF text exceeds the file size limit.';
  if (encoder.encode(JSON.stringify({ vcf_text: value })).length > limits.body_bytes)
    return 'The VCF exceeds the request limit after JSON encoding. Use a smaller file.';
  const count = vcfRecordCount(value);
  if (count > limits.vcf_records)
    return `Use up to ${limits.vcf_records.toLocaleString()} VCF records per analysis.`;
  return count ? '' : 'Add at least one VCF record.';
}

export const vcfRecordCount = (value: string) =>
  value.split('\n').filter((line) => line.trim() && !line.trimStart().startsWith('#')).length;
export const normalize = (value: string) => value.replace(/\s/g, '').toUpperCase();
export function invalidPositions(sequence: string): number[] {
  const seq = normalize(sequence);
  const bad: number[] = [];
  for (let i = 0; i < seq.length; i += 1) {
    const code = seq.charCodeAt(i);
    if (code !== 65 && code !== 67 && code !== 71 && code !== 84 && code !== 78) {
      bad.push(i + 1);
    }
  }
  return bad;
}
export function draftFingerprint(draft: Draft): string {
  const seq = draft.sequence;
  let hash1 = 2166136261;
  let hash2 = 0x9e3779b9;
  for (let i = 0; i < seq.length; i += 1) {
    const code = seq.charCodeAt(i);
    hash1 = Math.imul(hash1 ^ code, 16777619);
    hash2 = Math.imul(hash2 ^ (code + i), 2246822519);
  }
  const seqDigest = `${seq.length}:${hash1 >>> 0}:${hash2 >>> 0}`;
  return JSON.stringify({
    ...draft,
    sequence: seqDigest,
  });
}
export function parseFasta(text: string): { name: string; sequence: string }[] {
  const records: { name: string; sequence: string }[] = [];
  let current: { name: string; sequence: string } | undefined;
  for (const line of text.split(/\r?\n/)) {
    if (!line.trim()) continue;
    if (line.startsWith('>')) {
      current = { name: line.slice(1).trim() || `Record ${records.length + 1}`, sequence: '' };
      records.push(current);
    } else {
      if (!current) {
        current = { name: 'Pasted sequence', sequence: '' };
        records.push(current);
      }
      current.sequence += normalize(line);
    }
  }
  return records;
}

export function parseFastq(text: string): { name: string; sequence: string }[] {
  const records: { name: string; sequence: string }[] = [];
  const lines = text.split(/\r?\n/);
  let i = 0;

  while (i < lines.length) {
    const trimmed = lines[i].trim();
    if (!trimmed || !trimmed.startsWith('@')) {
      i += 1;
      continue;
    }

    const name = trimmed.slice(1).trim() || `Record ${records.length + 1}`;
    i += 1;

    let sequence = '';
    while (i < lines.length) {
      const seqTrimmed = lines[i].trim();
      if (seqTrimmed.startsWith('+')) break;
      if (seqTrimmed) sequence += normalize(seqTrimmed);
      i += 1;
    }

    if (i >= lines.length || !lines[i].trim().startsWith('+')) break;

    i += 1; // Consume '+' separator line
    const targetLen = sequence.length;
    let qualLen = 0;
    while (i < lines.length && qualLen < targetLen) {
      const qualChars = lines[i].replace(/\s/g, '');
      if (qualChars) qualLen += qualChars.length;
      i += 1;
    }
    if (targetLen === 0 && i < lines.length && !lines[i].trim()) {
      i += 1;
    }

    records.push({ name, sequence });
  }

  return records;
}

const genbankSectionPattern =
  /^\s*(?:LOCUS|DEFINITION|ACCESSION|VERSION|DBLINK|DBSOURCE|KEYWORDS|SOURCE|ORGANISM|REFERENCE|COMMENT|FEATURES|CONTIG|ORIGIN|BASE\s+COUNT|\/\/)\b/;

function formatGenBankName(locus: string, defLines: string[], index: number): string {
  const def = defLines.join(' ').replace(/\s+/g, ' ').trim();
  const cleanDef = def === '.' ? '' : def;
  if (locus && cleanDef && cleanDef !== locus) return `${locus} - ${cleanDef}`;
  return locus || cleanDef || `Record ${index + 1}`;
}

export function parseGenBank(text: string): { name: string; sequence: string }[] {
  const records: { name: string; sequence: string }[] = [];
  let locus = '';
  let defLines: string[] = [];
  let defIndent = 0;
  let inDefinition = false;
  let inOrigin = false;
  let seqParts: string[] = [];

  const flush = () => {
    records.push({
      name: formatGenBankName(locus, defLines, records.length),
      sequence: seqParts.join(''),
    });
    locus = '';
    defLines = [];
    inDefinition = false;
    inOrigin = false;
    seqParts = [];
  };

  for (const rawLine of text.split(/\r?\n/)) {
    const trimmed = rawLine.trim();
    const indent = rawLine.length - rawLine.trimStart().length;

    if (inOrigin) {
      if (trimmed === '//' || trimmed.startsWith('//')) {
        flush();
        continue;
      }
      if (/^\s*LOCUS\s+\S+/.test(rawLine)) {
        flush();
      } else {
        seqParts.push(normalize(rawLine.replace(/\d/g, '')));
        continue;
      }
    }

    if (!trimmed) {
      inDefinition = false;
      continue;
    }

    if (inDefinition && indent > defIndent && !/^\s*(?:ORIGIN(?:\s|$)|\/\/)/.test(rawLine)) {
      defLines.push(trimmed);
      continue;
    }

    const locusMatch = rawLine.match(/^\s*LOCUS(?:\s+(\S+))?/);
    if (locusMatch) {
      locus = locusMatch[1] || '';
      defLines = [];
      inDefinition = false;
      inOrigin = false;
      seqParts = [];
      continue;
    }

    const defMatch = rawLine.match(/^\s*DEFINITION(?:\s+(.*))?$/);
    if (defMatch) {
      inDefinition = true;
      defIndent = indent;
      const first = (defMatch[1] || '').trim();
      defLines = first ? [first] : [];
      continue;
    }

    if (/^\s*ORIGIN(?:\s|$)/.test(rawLine)) {
      inOrigin = true;
      inDefinition = false;
      continue;
    }

    if (inDefinition) {
      if (genbankSectionPattern.test(rawLine) || trimmed === '//') {
        inDefinition = false;
      } else {
        defLines.push(trimmed);
      }
    }
  }

  if (inOrigin) flush();
  return records;
}

export function parseSequenceRecords(
  text: string,
  filename?: string,
): { name: string; sequence: string }[] {
  const lower = (filename || '').toLowerCase();
  const isGbExt = /\.(gb|gbk|genbank)$/.test(lower);
  const hasGbMarkers = /(?:^|\r?\n)\s*LOCUS\b/.test(text) && /(?:^|\r?\n)\s*ORIGIN\b/.test(text);
  if (isGbExt || hasGbMarkers) return parseGenBank(text);

  const isFqExt = /\.(fastq|fq)$/.test(lower);
  const lines = text.split(/\r?\n/);
  const firstNonEmpty = lines.findIndex((line) => line.trim().length > 0);
  const hasFqMarkers =
    firstNonEmpty !== -1 &&
    lines[firstNonEmpty].trimStart().startsWith('@') &&
    lines.slice(firstNonEmpty + 1).some((line) => line.trimStart().startsWith('+'));
  if (isFqExt || hasFqMarkers) return parseFastq(text);

  return parseFasta(text);
}

const FORBIDDEN_MAGIC_SIGNATURES: readonly number[][] = [
  [0x89, 0x50, 0x4e, 0x47], // PNG
  [0xff, 0xd8, 0xff], // JPEG
  [0x47, 0x49, 0x46, 0x38], // GIF
  [0x25, 0x50, 0x44, 0x46], // PDF (%PDF)
  [0x4d, 0x5a], // Windows PE/EXE (MZ)
  [0x7f, 0x45, 0x4c, 0x46], // ELF
  [0x37, 0x7a, 0xbc, 0xaf], // 7z
  [0x52, 0x61, 0x72, 0x21], // RAR
];

function assertNoForbiddenBinaryMagic(bytes: Uint8Array): void {
  for (const sig of FORBIDDEN_MAGIC_SIGNATURES) {
    if (bytes.length >= sig.length && sig.every((b, idx) => bytes[idx] === b)) {
      throw new Error('Safe upload blocked: Binary or non-genomic file format detected.');
    }
  }
}

export function validateGenomePayloadText(text: string): void {
  const trimmed = text.trim();
  if (!trimmed) {
    throw new Error('Safe upload blocked: The uploaded file is empty.');
  }

  for (let i = 0; i < text.length; i += 1) {
    const code = text.charCodeAt(i);
    if ((code >= 0 && code <= 8) || (code >= 14 && code <= 31)) {
      throw new Error('Safe upload blocked: Binary or non-text content detected.');
    }
  }

  // 1. FASTA format
  if (trimmed.startsWith('>')) {
    const lines = trimmed.split(/\r?\n/);
    const seqLines = lines
      .map((line) => line.trim())
      .filter((line) => line.length > 0 && !line.startsWith('>'));
    if (seqLines.length === 0 || seqLines.some((line) => /[<>{};=]/.test(line))) {
      throw new Error(
        'Safe upload blocked: File content is not a valid genome sequence (FASTA, FASTQ, GenBank, or VCF).',
      );
    }
    return;
  }

  // 2. FASTQ format
  if (trimmed.startsWith('@') && /\r?\n\+/.test(trimmed)) {
    return;
  }

  // 3. GenBank format
  if (/(?:^|\r?\n)\s*LOCUS\b/.test(text) && /(?:^|\r?\n)\s*ORIGIN\b/.test(text)) {
    return;
  }

  // 4. VCF format
  if (/^##fileformat=VCF/i.test(trimmed) || /^#CHROM\tPOS\t/m.test(text)) {
    return;
  }
  const hasVcfRecordLine = text.split(/\r?\n/).some((rawLine) => {
    const line = rawLine.trim();
    if (!line || line.startsWith('#')) return false;
    const cols = line.split('\t');
    return (
      cols.length >= 8 &&
      /^\d+$/.test(cols[1]) &&
      /^[ACGTN.,*<>A-Za-z0-9_-]+$/.test(cols[3]) &&
      /^[ACGTN.,*<>A-Za-z0-9_-]+$/.test(cols[4])
    );
  });
  if (hasVcfRecordLine) {
    return;
  }

  // 5. Raw headerless DNA sequence
  const compact = trimmed.replace(/\s+/g, '');
  if (compact.length >= 4 && !/[^A-Za-z0-9]/.test(compact)) {
    let canonicalCount = 0;
    for (let i = 0; i < compact.length; i += 1) {
      const ch = compact.charCodeAt(i);
      // A/a, C/c, G/g, T/t, U/u, N/n
      if (
        ch === 65 ||
        ch === 97 ||
        ch === 67 ||
        ch === 99 ||
        ch === 71 ||
        ch === 103 ||
        ch === 84 ||
        ch === 116 ||
        ch === 85 ||
        ch === 117 ||
        ch === 78 ||
        ch === 110
      ) {
        canonicalCount += 1;
      }
    }
    if (canonicalCount / compact.length >= 0.7) {
      return;
    }
  }

  throw new Error(
    'Safe upload blocked: File content is not a valid genome sequence (FASTA, FASTQ, GenBank, or VCF).',
  );
}

async function readDecompressedText(
  stream: ReadableStream<Uint8Array>,
  maxBytes: number,
): Promise<string> {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let totalBytes = 0;
  let text = '';
  const magicHead = new Uint8Array(16);
  let magicLen = 0;
  let checkedMagic = false;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      if (!value) continue;
      if (!checkedMagic) {
        const take = Math.min(value.byteLength, 16 - magicLen);
        magicHead.set(value.subarray(0, take), magicLen);
        magicLen += take;
        if (magicLen >= 4) {
          assertNoForbiddenBinaryMagic(magicHead.subarray(0, magicLen));
          if (magicLen === 16) checkedMagic = true;
        }
      }
      totalBytes += value.byteLength;
      if (totalBytes > maxBytes) {
        await reader.cancel().catch(() => {});
        throw new Error('This file exceeds the maximum decompressed size limit.');
      }
      text += decoder.decode(value, { stream: true });
    }
    if (!checkedMagic && magicLen > 0) {
      assertNoForbiddenBinaryMagic(magicHead.subarray(0, magicLen));
    }
    text += decoder.decode();
    return text;
  } finally {
    reader.releaseLock();
  }
}

interface ZipCdEntry {
  compressedSize: number;
  uncompressedSize: number;
  isDir: boolean;
}

function readZipCentralDirectory(view: DataView, bytes: Uint8Array): Map<number, ZipCdEntry> {
  const cdByOffset = new Map<number, ZipCdEntry>();
  if (bytes.length < 22) return cdByOffset;

  const minPos = Math.max(0, bytes.length - 65557);
  let eocdPos = -1;
  for (let pos = bytes.length - 22; pos >= minPos; pos -= 1) {
    if (view.getUint32(pos, true) === 0x06054b50) {
      const commentLen = view.getUint16(pos + 20, true);
      if (pos + 22 + commentLen === bytes.length) {
        eocdPos = pos;
        break;
      }
    }
  }
  if (eocdPos === -1) return cdByOffset;

  const cdSize = view.getUint32(eocdPos + 12, true);
  const cdOffset = view.getUint32(eocdPos + 16, true);
  if (cdOffset === 0xffffffff || cdOffset + cdSize > eocdPos) return cdByOffset;

  const decoder = new TextDecoder();
  let cursor = cdOffset;
  const cdEnd = cdOffset + cdSize;
  while (cursor + 46 <= cdEnd && cursor + 46 <= bytes.length) {
    if (view.getUint32(cursor, true) !== 0x02014b50) break;
    const compressedSize = view.getUint32(cursor + 20, true);
    const uncompressedSize = view.getUint32(cursor + 24, true);
    const nameLen = view.getUint16(cursor + 28, true);
    const extraLen = view.getUint16(cursor + 30, true);
    const commentLen = view.getUint16(cursor + 32, true);
    const extAttr = view.getUint32(cursor + 38, true);
    const localHeaderOffset = view.getUint32(cursor + 42, true);
    if (cursor + 46 + nameLen > bytes.length) break;

    const name = decoder.decode(bytes.subarray(cursor + 46, cursor + 46 + nameLen));
    const isDir =
      name.endsWith('/') ||
      name.endsWith('\\') ||
      ((extAttr & 0x10) !== 0 && uncompressedSize === 0);
    cdByOffset.set(localHeaderOffset, { compressedSize, uncompressedSize, isDir });
    cursor += 46 + nameLen + extraLen + commentLen;
  }

  return cdByOffset;
}

function isMacMetadataEntry(name: string): boolean {
  if (/^__MACOSX(?:\/|\\)/i.test(name) || /(?:\/|\\)__MACOSX(?:\/|\\)/i.test(name)) {
    return true;
  }
  const base = name.split(/[/\\]/).pop() || '';
  return base.startsWith('._') || base === '.DS_Store';
}

const strictGenomeExtRe = /\.(fa|fasta|fna|ffn|faa|frn|fas|seq|fastq|fq|gb|gbk|genbank|vcf)$/i;
const allowedGenomeInnerExtRe =
  /\.(fa|fasta|fna|ffn|faa|frn|fas|seq|fastq|fq|gb|gbk|genbank|vcf|txt)$/i;
const allowedGenomeUploadExtRe =
  /\.(fa|fasta|fna|ffn|faa|frn|fas|seq|fastq|fq|gb|gbk|genbank|vcf|txt|zip|gz|bgz)$/i;

interface ZipCandidate {
  entryName: string;
  method: number;
  dataStart: number;
  compSize: number;
  uncompSize: number;
  flags: number;
}

async function readZipEntry(file: File, maxBytes: number): Promise<{ text: string; name: string }> {
  const buffer = await file.arrayBuffer();
  const bytes = new Uint8Array(buffer);
  const view = new DataView(buffer);
  const decoder = new TextDecoder();
  const cdByOffset = readZipCentralDirectory(view, bytes);

  const candidates: ZipCandidate[] = [];
  let offset = 0;
  while (offset + 30 <= bytes.length) {
    if (view.getUint32(offset, true) !== 0x04034b50) {
      if (offset === 0) throw new Error('Invalid ZIP archive: missing local file header.');
      break;
    }

    const flags = view.getUint16(offset + 6, true);
    const method = view.getUint16(offset + 8, true);
    const localCompSize = view.getUint32(offset + 18, true);
    const localUncompSize = view.getUint32(offset + 22, true);
    const nameLen = view.getUint16(offset + 26, true);
    const extraLen = view.getUint16(offset + 28, true);
    const dataStart = offset + 30 + nameLen + extraLen;
    if (dataStart > bytes.length) throw new Error('Invalid or truncated ZIP header.');

    const entryName = decoder.decode(bytes.subarray(offset + 30, offset + 30 + nameLen));
    const cdInfo = cdByOffset.get(offset);
    const hasDataDescriptor = (flags & 0x08) !== 0;

    let compSize = localCompSize;
    let uncompSize = localUncompSize;
    let descriptorLen = 0;

    if (hasDataDescriptor && localCompSize === 0) {
      if (cdInfo) {
        compSize = cdInfo.compressedSize;
        uncompSize = cdInfo.uncompressedSize;
      } else {
        let found = false;
        for (let pos = dataStart; pos + 16 <= bytes.length; pos += 1) {
          if (
            view.getUint32(pos, true) === 0x08074b50 &&
            view.getUint32(pos + 8, true) === pos - dataStart
          ) {
            compSize = pos - dataStart;
            uncompSize = view.getUint32(pos + 12, true);
            descriptorLen = 16;
            found = true;
            break;
          }
        }
        if (!found) {
          throw new Error('ZIP entry uses a data descriptor without size metadata.');
        }
      }
    }

    if (hasDataDescriptor && descriptorLen === 0 && dataStart + compSize + 4 <= bytes.length) {
      descriptorLen = view.getUint32(dataStart + compSize, true) === 0x08074b50 ? 16 : 12;
    }

    const isDirectory =
      entryName.endsWith('/') || entryName.endsWith('\\') || (cdInfo?.isDir ?? false);
    if (!isDirectory && !isMacMetadataEntry(entryName)) {
      candidates.push({ entryName, method, dataStart, compSize, uncompSize, flags });
    }
    offset = dataStart + compSize + descriptorLen;
  }

  if (candidates.length === 0) {
    throw new Error('This ZIP archive does not contain any files.');
  }
  const chosen =
    candidates.find((c) => strictGenomeExtRe.test(c.entryName)) ||
    candidates.find((c) => allowedGenomeInnerExtRe.test(c.entryName)) ||
    null;
  if (!chosen) {
    throw new Error(
      'Safe upload blocked: This ZIP archive does not contain a supported genome sequence file (.fasta, .fa, .fna, .fastq, .fq, .gbk, .vcf).',
    );
  }

  if ((chosen.flags & 0x01) !== 0) {
    throw new Error('Encrypted ZIP archives are not supported.');
  }
  if (chosen.dataStart + chosen.compSize > bytes.length) {
    throw new Error('Invalid or truncated ZIP entry.');
  }

  const payload = bytes.slice(chosen.dataStart, chosen.dataStart + chosen.compSize);
  if (chosen.method === 0) {
    if (payload.byteLength > maxBytes) {
      throw new Error('This file exceeds the maximum decompressed size limit.');
    }
    assertNoForbiddenBinaryMagic(payload);
    const text = decoder.decode(payload);
    validateGenomePayloadText(text);
    return { text, name: chosen.entryName };
  }

  if (chosen.method === 8) {
    if (chosen.uncompSize > maxBytes) {
      throw new Error('This file exceeds the maximum decompressed size limit.');
    }
    if (typeof DecompressionStream === 'undefined') {
      throw new Error('Compressed files are not supported in this browser.');
    }
    const stream = new Blob([payload]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
    const text = await readDecompressedText(stream, maxBytes);
    validateGenomePayloadText(text);
    return { text, name: chosen.entryName };
  }

  throw new Error(`Unsupported ZIP compression method (${chosen.method}).`);
}

export async function readUploadedFile(
  file: File,
  maxBytes = 50 * 1024 * 1024,
): Promise<{ text: string; name: string }> {
  const lowerName = file.name.toLowerCase();
  if (!allowedGenomeUploadExtRe.test(lowerName)) {
    throw new Error(
      'Safe upload blocked: Unsupported file extension. Upload a genome sequence file (.fasta, .fa, .fna, .fastq, .fq, .gbk, .vcf) or a .zip/.gz archive.',
    );
  }

  if (lowerName.endsWith('.gz') || lowerName.endsWith('.bgz')) {
    const innerName = file.name.replace(/\.(bgz|gz)$/i, '');
    if (!allowedGenomeInnerExtRe.test(innerName.toLowerCase())) {
      throw new Error(
        'Safe upload blocked: Compressed archive must wrap a supported genome file (.fasta, .fastq, .gbk, .vcf).',
      );
    }
    if (typeof DecompressionStream === 'undefined') {
      throw new Error('Compressed files are not supported in this browser.');
    }
    const stream = file.stream().pipeThrough(new DecompressionStream('gzip'));
    const text = await readDecompressedText(stream, maxBytes);
    validateGenomePayloadText(text);
    return { text, name: innerName };
  }

  if (lowerName.endsWith('.zip')) {
    return readZipEntry(file, maxBytes);
  }

  if (file.size > maxBytes) {
    throw new Error('This file exceeds the maximum allowed file size limit.');
  }
  const headerBytes = new Uint8Array(await file.slice(0, 16).arrayBuffer());
  assertNoForbiddenBinaryMagic(headerBytes);
  const text = await file.text();
  validateGenomePayloadText(text);
  return { text, name: file.name };
}

export interface SequenceComposition {
  totalBases: number;
  aPct: number;
  cPct: number;
  gPct: number;
  tPct: number;
  nPct: number;
  gcPct: number;
  atPct: number;
  topKmers: { kmer: string; count: number; pct: number }[];
}

export function sequenceComposition(sequence: string): SequenceComposition {
  const seq = normalize(sequence);
  const totalBases = seq.length;
  if (totalBases === 0) {
    return {
      totalBases: 0,
      aPct: 0,
      cPct: 0,
      gPct: 0,
      tPct: 0,
      nPct: 0,
      gcPct: 0,
      atPct: 0,
      topKmers: [],
    };
  }

  let a = 0;
  let c = 0;
  let g = 0;
  let t = 0;
  let n = 0;
  for (let i = 0; i < totalBases; i += 1) {
    switch (seq[i]) {
      case 'A':
        a += 1;
        break;
      case 'C':
        c += 1;
        break;
      case 'G':
        g += 1;
        break;
      case 'T':
        t += 1;
        break;
      case 'N':
        n += 1;
        break;
    }
  }

  const kmerCounts = new Map<string, number>();
  let totalKmers = 0;
  for (let i = 0; i <= totalBases - 3; i += 1) {
    const kmer = seq.slice(i, i + 3);
    if (/^[ACGT]{3}$/.test(kmer)) {
      kmerCounts.set(kmer, (kmerCounts.get(kmer) || 0) + 1);
      totalKmers += 1;
    }
  }

  const topKmers = [...kmerCounts.entries()]
    .sort((left, right) => {
      if (right[1] !== left[1]) return right[1] - left[1];
      return left[0] < right[0] ? -1 : left[0] > right[0] ? 1 : 0;
    })
    .slice(0, 5)
    .map(([kmer, count]) => ({
      kmer,
      count,
      pct: totalKmers ? (count / totalKmers) * 100 : 0,
    }));

  const pct = (count: number) => (count / totalBases) * 100;
  return {
    totalBases,
    aPct: pct(a),
    cPct: pct(c),
    gPct: pct(g),
    tPct: pct(t),
    nPct: pct(n),
    gcPct: pct(g + c),
    atPct: pct(a + t),
    topKmers,
  };
}

export function sliceForClassification(
  sequence: string,
  windowStart = 1,
  maxLen = defaultLimits.classify,
): { sequence: string; start: number; end: number } {
  const safeMax = Math.max(1, Math.floor(maxLen));
  const maxStart = Math.max(1, sequence.length - safeMax + 1);
  const rawStart = Number.isFinite(windowStart) ? Math.floor(windowStart) : 1;
  const start = Math.min(Math.max(1, rawStart), maxStart);
  const sliced = sequence.slice(start - 1, start - 1 + safeMax);
  return { sequence: sliced, start, end: start + sliced.length - 1 };
}

export function sliceForMutation(
  sequence: string,
  position: number,
  cdsStart = 1,
  maxLen = defaultLimits.mutation,
): {
  sequence: string;
  position: number;
  cdsStart: number;
  offset: number;
  codonOffset: number;
  start: number;
  end: number;
} {
  if (sequence.length <= maxLen) {
    return {
      sequence,
      position,
      cdsStart,
      offset: 0,
      codonOffset: 0,
      start: 1,
      end: sequence.length,
    };
  }

  const safeMax = Math.max(1, Math.floor(maxLen));
  const clampedPos = Math.min(Math.max(1, Math.floor(position)), sequence.length);
  const maxStart = Math.max(1, sequence.length - safeMax + 1);
  let start = Math.max(1, Math.min(maxStart, clampedPos - Math.floor(safeMax / 2)));

  const rem = (((start - cdsStart) % 3) + 3) % 3;
  if (rem !== 0) {
    const up = start + (3 - rem);
    const down = start - rem;
    const fits = (cand: number) =>
      cand >= 1 &&
      cand <= sequence.length &&
      cand <= clampedPos &&
      clampedPos <= cand + safeMax - 1;
    if (up <= maxStart && fits(up)) {
      start = up;
    } else if (fits(down)) {
      start = down;
    } else if (fits(up)) {
      start = up;
    }
  }

  const offset = start - 1;
  const sliced = sequence.slice(offset, offset + safeMax);
  const end = offset + sliced.length;
  const cdsOffset =
    cdsStart > offset ? cdsStart - offset : ((((cdsStart - start) % 3) + 3) % 3) + 1;
  const codonOffset = cdsStart <= offset ? Math.floor((start - cdsStart) / 3) : 0;

  return {
    sequence: sliced,
    position: clampedPos - offset,
    cdsStart: cdsOffset,
    offset,
    codonOffset,
    start,
    end,
  };
}

export function applyMutationSliceOffset(
  response: Schema['MutationResponse'],
  slice: ReturnType<typeof sliceForMutation>,
  totalLength: number,
): Schema['MutationResponse'] {
  if (slice.offset === 0) return response;

  const shiftedPosition = response.position + slice.offset;
  const shiftedStart = response.scored_window_start + slice.offset;
  const shiftedEnd = response.scored_window_end + slice.offset;

  let interpretation = response.interpretation.replace(
    /\bSequence comparison at base \d+\b/,
    `Sequence comparison at base ${shiftedPosition}`,
  );

  let codonInfo = response.codon_info;
  if (codonInfo && slice.codonOffset > 0) {
    const updatedCodon = { ...codonInfo };
    const rawNum = updatedCodon.codon_number;
    if (typeof rawNum === 'number' && rawNum > 0) {
      const shiftedCodon = rawNum + slice.codonOffset;
      updatedCodon.codon_number = shiftedCodon;
      if (typeof updatedCodon.hgvs_protein === 'string') {
        updatedCodon.hgvs_protein = updatedCodon.hgvs_protein.replace(
          /^(p\.[A-Za-z]+)\d+/,
          `$1${shiftedCodon}`,
        );
      }
      if (typeof updatedCodon.description === 'string') {
        updatedCodon.description = updatedCodon.description.replace(
          /\bat codon \d+\b/g,
          `at codon ${shiftedCodon}`,
        );
      }
      interpretation = interpretation.replace(/\bat codon \d+\b/g, `at codon ${shiftedCodon}`);
    }
    codonInfo = updatedCodon;
  }

  return {
    ...response,
    position: shiftedPosition,
    scored_window_start: shiftedStart,
    scored_window_end: shiftedEnd,
    interpretation,
    codon_info: codonInfo,
    warnings: [
      ...(response.warnings || []),
      `Scored using a frame-aligned window: bases ${slice.start.toLocaleString()}–${slice.end.toLocaleString()} of ${totalLength.toLocaleString()} bp.`,
    ],
  };
}

export function chunkForAmr(
  sequence: string,
  maxLen = defaultLimits.amr,
  overlap = 2000,
): { sequence: string; offset: number; start: number; end: number }[] {
  if (!sequence.length) return [];
  const safeMax = Math.max(1, Math.floor(maxLen));
  if (sequence.length <= safeMax) {
    return [{ sequence, offset: 0, start: 1, end: sequence.length }];
  }

  const safeOverlap =
    overlap >= safeMax ? Math.floor(safeMax / 2) : Math.max(0, Math.floor(overlap));
  const step = Math.max(1, safeMax - safeOverlap);
  const chunks: { sequence: string; offset: number; start: number; end: number }[] = [];

  for (let offset = 0; offset < sequence.length; offset += step) {
    const sliced = sequence.slice(offset, offset + safeMax);
    const start = offset + 1;
    const end = offset + sliced.length;
    chunks.push({ sequence: sliced, offset, start, end });
    if (end >= sequence.length) break;
  }

  return chunks;
}

export function mergeAmrChunks(
  chunks: { res: Schema['AmrResponse']; offset: number; length: number }[],
  totalLength: number,
): Schema['AmrResponse'] {
  const hitMap = new Map<string, Schema['AmrHit']>();
  const fragmentMap = new Map<string, Schema['AmrHit']>();
  const warningSet = new Set<string>();
  let coordinateSystem = '1-based inclusive, original input sequence';
  let modelVersion = '3.1.0';
  let provenance =
    'Local pairwise alignment; identity = exact matches / alignment columns (including gaps)';

  const upsertMatch = (
    map: Map<string, Schema['AmrHit']>,
    item: Schema['AmrHit'],
    chunkOffset: number,
    chunkLength: number,
  ) => {
    const adjusted: Schema['AmrHit'] = {
      ...item,
      match_start: item.match_start + chunkOffset,
      match_end: item.match_end + chunkOffset,
      query_coverage_pct: Number(
        ((item.query_coverage_pct * chunkLength) / Math.max(1, totalLength)).toFixed(2),
      ),
    };
    const key = `${adjusted.gene_id}:${adjusted.strand}:${adjusted.match_start}:${adjusted.match_end}`;
    const existing = map.get(key);
    if (!existing || adjusted.identity_pct > existing.identity_pct) {
      map.set(key, adjusted);
    }
  };

  chunks.forEach(({ res, offset, length }, idx) => {
    if (idx === 0) {
      coordinateSystem = res.coordinate_system;
      modelVersion = res.model_version;
      provenance = res.provenance;
    }
    for (const w of res.warnings || []) warningSet.add(w);
    for (const h of res.hits) upsertMatch(hitMap, h, offset, length);
    for (const f of res.fragments || []) upsertMatch(fragmentMap, f, offset, length);
  });

  const hits = [...hitMap.values()].sort((a, b) => b.identity_pct - a.identity_pct);
  const fragments = [...fragmentMap.values()].sort((a, b) => b.identity_pct - a.identity_pct);
  const overlapWarning =
    'Different reference labels match overlapping coordinates on the same strand. These hits may describe the same input region.';
  if (
    !warningSet.has(overlapWarning) &&
    hits.some((left, idx) =>
      hits
        .slice(idx + 1)
        .some(
          (right) =>
            left.gene_id !== right.gene_id &&
            left.strand === right.strand &&
            Math.max(left.match_start, right.match_start) <=
              Math.min(left.match_end, right.match_end),
        ),
    )
  ) {
    warningSet.add(overlapWarning);
  }
  if (chunks.length > 1) {
    warningSet.add(
      `Scanned ${totalLength.toLocaleString()} bp sequentially across ${chunks.length} overlapping contig chunks.`,
    );
  }

  return {
    total_hits: hits.length,
    hits,
    fragments,
    targeted_drug_classes: [...new Set(hits.map((h) => h.drug_class))].sort(),
    top_identity_pct: hits[0]?.identity_pct ?? 0,
    interpretation: `${hits.length} gene-level match(es) meet 80% reference coverage; ${fragments.length} partial match(es) are listed separately. Sequence similarity alone does not establish organism susceptibility.`,
    warnings: [...warningSet],
    coordinate_system: coordinateSystem,
    model_version: modelVersion,
    provenance,
  };
}

export function chunkVcfRecords(
  vcfText: string,
  limits = defaultLimits,
): { batchText: string; lineNumbers: number[] }[] {
  const headers: string[] = [];
  const dataRows: { line: string; lineNumber: number }[] = [];
  const lines = vcfText.split(/\r?\n/);
  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i];
    if (!line.trim()) continue;
    if (line.trimStart().startsWith('#')) headers.push(line);
    else dataRows.push({ line, lineNumber: i + 1 });
  }
  if (!dataRows.length) return [];

  const encoder = new TextEncoder();
  const jsonContentBytes = (value: string) => encoder.encode(JSON.stringify(value)).length - 2;
  const shellBytes = encoder.encode(JSON.stringify({ vcf_text: '' })).length;
  const headerText = headers.join('\n');
  const headerBytes = headers.length ? jsonContentBytes(headerText) : 0;
  const newlineBytes = 2;
  const maxRecords = Math.max(1, Math.floor(limits.vcf_records));

  const batches: { batchText: string; lineNumbers: number[] }[] = [];
  let currentRecords: string[] = [];
  let currentLines: number[] = [];
  let currentBytes = shellBytes + headerBytes;

  for (const row of dataRows) {
    const lineBytes = jsonContentBytes(row.line);
    const sepBytes = headers.length > 0 || currentRecords.length > 0 ? newlineBytes : 0;
    const nextBytes = currentBytes + sepBytes + lineBytes;

    if (
      currentRecords.length > 0 &&
      (currentRecords.length >= maxRecords || nextBytes > limits.body_bytes)
    ) {
      batches.push({
        batchText: [...headers, ...currentRecords].join('\n'),
        lineNumbers: currentLines,
      });
      currentRecords = [row.line];
      currentLines = [row.lineNumber];
      currentBytes = shellBytes + headerBytes + (headers.length > 0 ? newlineBytes : 0) + lineBytes;
    } else {
      currentRecords.push(row.line);
      currentLines.push(row.lineNumber);
      currentBytes = nextBytes;
    }
  }

  if (currentRecords.length > 0) {
    batches.push({
      batchText: [...headers, ...currentRecords].join('\n'),
      lineNumbers: currentLines,
    });
  }

  return batches;
}

export function chunkVcfText(vcfText: string, limits = defaultLimits): string[] {
  return chunkVcfRecords(vcfText, limits).map((batch) => batch.batchText);
}

export function mergeVcfBatches(
  responses: Schema['VcfBatchResponse'][],
  batchLineNumbers: number[][],
): Schema['VcfBatchResponse'] {
  const variants: Schema['VcfVariantResult'][] = [];
  const warningSet = new Set<string>();
  let headerLines: string[] = [];
  let totalVariants = 0;
  let scoredCount = 0;
  let unsupportedCount = 0;
  let invalidCount = 0;
  let pathogenicCount = 0;
  let benignCount = 0;
  let vusCount = 0;
  let modelVersion = '3.1.0';
  let provenance = 'Local research prototype; independent biological validation pending';

  responses.forEach((res, batchIdx) => {
    if (batchIdx === 0) {
      headerLines = res.header_lines || [];
      modelVersion = res.model_version;
      provenance = res.provenance;
    }
    const lineNums = batchLineNumbers[batchIdx] || [];
    res.variants.forEach((variant, rowIdx) => {
      variants.push({
        ...variant,
        line_number: lineNums[rowIdx] ?? variant.line_number,
      });
    });
    totalVariants += res.total_variants;
    scoredCount += res.scored_count;
    unsupportedCount += res.unsupported_count;
    invalidCount += res.invalid_count;
    pathogenicCount += res.pathogenic_count;
    benignCount += res.benign_count;
    vusCount += res.vus_count;
    for (const w of res.warnings || []) warningSet.add(w);
  });

  if (responses.length > 1) {
    warningSet.add(
      `Inspected ${totalVariants.toLocaleString()} VCF records sequentially across ${responses.length} batches.`,
    );
  }

  return {
    variants,
    total_variants: totalVariants,
    scored_count: scoredCount,
    unsupported_count: unsupportedCount,
    invalid_count: invalidCount,
    pathogenic_count: pathogenicCount,
    benign_count: benignCount,
    vus_count: vusCount,
    header_lines: headerLines,
    model_version: modelVersion,
    provenance,
    warnings: [...warningSet],
  };
}
export function download(name: string, content: string, mime = 'application/json') {
  const url = URL.createObjectURL(new Blob([content], { type: mime }));
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export function csv(rows: Record<string, unknown>[]) {
  const keys = [...new Set(rows.flatMap(Object.keys))];
  const cell = (value: unknown) => {
    let text =
      value == null ? '' : typeof value === 'object' ? JSON.stringify(value) : String(value);
    if (/^[=+@\-\t\r]/.test(text)) text = `'${text}`;
    return `"${text.replaceAll('"', '""')}"`;
  };
  return [
    keys.map(cell).join(','),
    ...rows.map((row) => keys.map((key) => cell(row[key])).join(',')),
  ].join('\r\n');
}
