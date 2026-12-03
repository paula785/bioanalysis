import { describe, expect, it } from 'vitest';
import {
  applyMutationSliceOffset,
  chunkForAmr,
  chunkVcfRecords,
  chunkVcfText,
  csv,
  defaultLimits,
  draftFingerprint,
  emptyDraft,
  invalidPositions,
  mergeAmrChunks,
  mergeVcfBatches,
  normalize,
  parseFasta,
  parseFastq,
  parseGenBank,
  parseSequenceRecords,
  readUploadedFile,
  sequenceComposition,
  sliceForClassification,
  sliceForMutation,
  validateGenomePayloadText,
  vcfInputError,
  vcfRecordCount,
  type Schema,
} from './domain';

describe('sequence import integrity', () => {
  it('keeps FASTA records separate and preserves invalid characters for review', () => {
    const records = parseFasta('>first\nac gt\n>second\nACZ12T\n');
    expect(records).toEqual([
      { name: 'first', sequence: 'ACGT' },
      { name: 'second', sequence: 'ACZ12T' },
    ]);
    expect(invalidPositions(records[1].sequence)).toEqual([3, 4, 5]);
  });
  it('removes whitespace without deleting illegal bases', () => {
    expect(normalize(' a c\nZ12t ')).toBe('ACZ12T');
  });
  it('does not mistake an empty FASTA record for another record', () => {
    expect(parseFasta('>empty\n>full\nATGC')).toEqual([
      { name: 'empty', sequence: '' },
      { name: 'full', sequence: 'ATGC' },
    ]);
  });
});

it('checks the UTF-8 size of the actual JSON body, including escaping', () => {
  const vcf = 'chr1\t10\télément\tA\tG\t.\tPASS\t.\n';
  const bodyBytes = new TextEncoder().encode(JSON.stringify({ vcf_text: vcf })).length;
  const limits = { ...defaultLimits, body_bytes: bodyBytes };
  expect(vcfInputError(vcf, limits)).toBe('');
  expect(vcfInputError(vcf, { ...limits, body_bytes: bodyBytes - 1 })).toContain('JSON encoding');
});

describe('safe export', () => {
  it('quotes CSV fields and prevents spreadsheet formula evaluation', () => {
    const exported = csv([{ id: '=1+1', comment: 'A,"B"\nC', score: 0.4 }]);
    expect(exported).toContain('"\'=1+1"');
    expect(exported).toContain('"A,""B""\nC"');
    expect(exported).toContain('"0.4"');
  });
});

async function compressBytes(
  input: string | Uint8Array,
  format: 'gzip' | 'deflate-raw',
): Promise<Uint8Array<ArrayBuffer>> {
  const raw = typeof input === 'string' ? new TextEncoder().encode(input) : new Uint8Array(input);
  const stream = new Blob([raw]).stream().pipeThrough(new CompressionStream(format));
  const buf = await new Response(stream).arrayBuffer();
  return new Uint8Array(buf);
}

function crc32(bytes: Uint8Array): number {
  let crc = 0xffffffff;
  for (const byte of bytes) {
    crc ^= byte;
    for (let bit = 0; bit < 8; bit += 1) {
      crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0);
    }
  }
  return (crc ^ 0xffffffff) >>> 0;
}

interface TestZipEntry {
  name: string;
  uncompressed: Uint8Array;
  compressed: Uint8Array;
  method: 0 | 8;
  useDataDescriptor?: boolean;
}

function buildTestZip(entries: TestZipEntry[], includeCentralDir = true): Uint8Array<ArrayBuffer> {
  const encoder = new TextEncoder();
  const parts: Uint8Array[] = [];
  const cdRecords: Uint8Array[] = [];
  let offset = 0;

  for (const entry of entries) {
    const nameBytes = encoder.encode(entry.name);
    const flags = entry.useDataDescriptor ? 0x0008 : 0x0000;
    const crc = crc32(entry.uncompressed);
    const compSize = entry.compressed.byteLength;
    const uncompSize = entry.uncompressed.byteLength;

    const lfh = new Uint8Array(30 + nameBytes.length);
    const lfhView = new DataView(lfh.buffer);
    lfhView.setUint32(0, 0x04034b50, true);
    lfhView.setUint16(4, 20, true);
    lfhView.setUint16(6, flags, true);
    lfhView.setUint16(8, entry.method, true);
    lfhView.setUint32(14, entry.useDataDescriptor ? 0 : crc, true);
    lfhView.setUint32(18, entry.useDataDescriptor ? 0 : compSize, true);
    lfhView.setUint32(22, entry.useDataDescriptor ? 0 : uncompSize, true);
    lfhView.setUint16(26, nameBytes.length, true);
    lfh.set(nameBytes, 30);
    parts.push(lfh, entry.compressed);

    let ddLen = 0;
    if (entry.useDataDescriptor) {
      const dd = new Uint8Array(16);
      const ddView = new DataView(dd.buffer);
      ddView.setUint32(0, 0x08074b50, true);
      ddView.setUint32(4, crc, true);
      ddView.setUint32(8, compSize, true);
      ddView.setUint32(12, uncompSize, true);
      parts.push(dd);
      ddLen = 16;
    }

    if (includeCentralDir) {
      const cd = new Uint8Array(46 + nameBytes.length);
      const cdView = new DataView(cd.buffer);
      cdView.setUint32(0, 0x02014b50, true);
      cdView.setUint16(4, 20, true);
      cdView.setUint16(6, 20, true);
      cdView.setUint16(8, flags, true);
      cdView.setUint16(10, entry.method, true);
      cdView.setUint32(16, crc, true);
      cdView.setUint32(20, compSize, true);
      cdView.setUint32(24, uncompSize, true);
      cdView.setUint16(28, nameBytes.length, true);
      cdView.setUint32(38, entry.name.endsWith('/') ? 0x10 : 0, true);
      cdView.setUint32(42, offset, true);
      cd.set(nameBytes, 46);
      cdRecords.push(cd);
    }

    offset += lfh.byteLength + compSize + ddLen;
  }

  if (includeCentralDir) {
    const cdStart = offset;
    let cdSize = 0;
    for (const cd of cdRecords) {
      parts.push(cd);
      cdSize += cd.byteLength;
    }
    const eocd = new Uint8Array(22);
    const eocdView = new DataView(eocd.buffer);
    eocdView.setUint32(0, 0x06054b50, true);
    eocdView.setUint16(8, entries.length, true);
    eocdView.setUint16(10, entries.length, true);
    eocdView.setUint32(12, cdSize, true);
    eocdView.setUint32(16, cdStart, true);
    parts.push(eocd);
  }

  const totalLen = parts.reduce((sum, part) => sum + part.byteLength, 0);
  const out = new Uint8Array(totalLen);
  let cursor = 0;
  for (const part of parts) {
    out.set(part, cursor);
    cursor += part.byteLength;
  }
  return out;
}

describe('draft defaults', () => {
  it('initializes windowStart to 1 in emptyDraft()', () => {
    expect(emptyDraft().windowStart).toBe(1);
  });
});

describe('multi-format sequence parsing', () => {
  it('parses FASTQ records including multi-line quality lines starting with @ or +', () => {
    const fastq = [
      '@read1 chr1',
      'acgt',
      'tgca',
      '+read1',
      '@III',
      '+JJJ',
      '@read2 invalid bases',
      'ACZ12T',
      '+',
      'IIIIII',
    ].join('\n');

    const records = parseFastq(fastq);
    expect(records).toEqual([
      { name: 'read1 chr1', sequence: 'ACGTTGCA' },
      { name: 'read2 invalid bases', sequence: 'ACZ12T' },
    ]);
    expect(invalidPositions(records[1].sequence)).toEqual([3, 4, 5]);
  });

  it('parses single and multi-record GenBank files and strips line numbers/whitespace', () => {
    const gb = [
      'LOCUS       SCU49845     5028 bp    DNA     linear   PLN',
      'DEFINITION  Saccharomyces cerevisiae TCP1-beta gene,',
      '            partial cds.',
      'FEATURES             Location/Qualifiers',
      'ORIGIN',
      '        1 gatcctccat atacaacggt',
      '       21 atctccacct',
      '//',
      'LOCUS       TEST_ONLY    8 bp    DNA',
      'ORIGIN',
      '        1 atgc xzta',
      '//',
    ].join('\n');

    const records = parseGenBank(gb);
    expect(records).toEqual([
      {
        name: 'SCU49845 - Saccharomyces cerevisiae TCP1-beta gene, partial cds.',
        sequence: 'GATCCTCCATATACAACGGTATCTCCACCT',
      },
      {
        name: 'TEST_ONLY',
        sequence: 'ATGCXZTA',
      },
    ]);
    expect(invalidPositions(records[1].sequence)).toEqual([5, 6]);
  });

  it('auto-detects GenBank, FASTQ, and FASTA formats by filename or content', () => {
    const gbText = 'LOCUS       GB1 8 bp DNA\nORIGIN\n  1 atgcatgc\n//\n';
    expect(parseSequenceRecords(gbText)).toEqual([{ name: 'GB1', sequence: 'ATGCATGC' }]);
    expect(parseSequenceRecords(gbText, 'sample.gbk')).toEqual([
      { name: 'GB1', sequence: 'ATGCATGC' },
    ]);

    const fqText = '@r1\nacgt\n+\nIIII\n';
    expect(parseSequenceRecords(fqText)).toEqual([{ name: 'r1', sequence: 'ACGT' }]);
    expect(parseSequenceRecords(fqText, 'reads.fq')).toEqual([{ name: 'r1', sequence: 'ACGT' }]);

    const faText = '>f1\nacgt\n';
    expect(parseSequenceRecords(faText, 'seq.fasta')).toEqual([{ name: 'f1', sequence: 'ACGT' }]);
    expect(parseSequenceRecords('atgc')).toEqual([{ name: 'Pasted sequence', sequence: 'ATGC' }]);
  });
});

describe('readUploadedFile compressed and plain handling', () => {
  it('reads plain text files and enforces maxBytes', async () => {
    const file = new File(['>seq1\nATGCATGC\n'], 'sample.fasta', { type: 'text/plain' });
    await expect(readUploadedFile(file)).resolves.toEqual({
      text: '>seq1\nATGCATGC\n',
      name: 'sample.fasta',
    });
    await expect(readUploadedFile(file, 5)).rejects.toThrow(/size limit/i);
  });

  it('decompresses .gz and .bgz files and enforces decompressed maxBytes', async () => {
    const content = '>gz_seq\n' + 'ACGT'.repeat(50);
    const gzBytes = await compressBytes(content, 'gzip');
    const gzFile = new File([gzBytes], 'reads.fastq.gz');
    const bgzFile = new File([gzBytes], 'variants.vcf.bgz');

    await expect(readUploadedFile(gzFile)).resolves.toEqual({
      text: content,
      name: 'reads.fastq',
    });
    await expect(readUploadedFile(bgzFile)).resolves.toEqual({
      text: content,
      name: 'variants.vcf',
    });
    await expect(readUploadedFile(gzFile, 40)).rejects.toThrow(
      'This file exceeds the maximum decompressed size limit.',
    );
  });

  it('reads stored and deflated .zip archives, skipping directories and handling bit 3 descriptors', async () => {
    const encoder = new TextEncoder();
    const fastaText = '>zip_rec\nATGCGATCGATC\n';
    const fastaBytes = encoder.encode(fastaText);
    const deflatedBytes = await compressBytes(fastaBytes, 'deflate-raw');

    const storedZip = buildTestZip([
      {
        name: 'nested/',
        uncompressed: new Uint8Array(0),
        compressed: new Uint8Array(0),
        method: 0,
      },
      { name: 'nested/seq.fasta', uncompressed: fastaBytes, compressed: fastaBytes, method: 0 },
    ]);
    await expect(readUploadedFile(new File([storedZip], 'stored.zip'))).resolves.toEqual({
      text: fastaText,
      name: 'nested/seq.fasta',
    });

    const deflatedZip = buildTestZip([
      { name: 'dir/', uncompressed: new Uint8Array(0), compressed: new Uint8Array(0), method: 0 },
      {
        name: 'dir/reads.fq',
        uncompressed: fastaBytes,
        compressed: deflatedBytes,
        method: 8,
        useDataDescriptor: true,
      },
    ]);
    await expect(readUploadedFile(new File([deflatedZip], 'deflated.zip'))).resolves.toEqual({
      text: fastaText,
      name: 'dir/reads.fq',
    });

    const noCdDescriptorZip = buildTestZip(
      [
        {
          name: 'streamed.gb',
          uncompressed: fastaBytes,
          compressed: deflatedBytes,
          method: 8,
          useDataDescriptor: true,
        },
      ],
      false,
    );
    await expect(readUploadedFile(new File([noCdDescriptorZip], 'streamed.zip'))).resolves.toEqual({
      text: fastaText,
      name: 'streamed.gb',
    });

    const bigText = 'ATGC'.repeat(100);
    const bigBytes = encoder.encode(bigText);
    const bigDeflated = await compressBytes(bigBytes, 'deflate-raw');
    const bigZip = buildTestZip([
      { name: 'big.fa', uncompressed: bigBytes, compressed: bigDeflated, method: 8 },
    ]);
    await expect(readUploadedFile(new File([bigZip], 'big.zip'), 50)).rejects.toThrow(
      'This file exceeds the maximum decompressed size limit.',
    );

    const macMetaBytes = encoder.encode('AppleDouble metadata');
    const macZip = buildTestZip([
      {
        name: '__MACOSX/._seq.fasta',
        uncompressed: macMetaBytes,
        compressed: macMetaBytes,
        method: 0,
      },
      {
        name: '._hidden.fa',
        uncompressed: macMetaBytes,
        compressed: macMetaBytes,
        method: 0,
      },
      {
        name: 'seq.fasta',
        uncompressed: fastaBytes,
        compressed: fastaBytes,
        method: 0,
      },
    ]);
    await expect(readUploadedFile(new File([macZip], 'mac.zip'))).resolves.toEqual({
      text: fastaText,
      name: 'seq.fasta',
    });
  });
});

describe('sequence composition and windowing helpers', () => {
  it('computes base percentages and top 5 canonical 3-mers', () => {
    const empty = sequenceComposition('');
    expect(empty).toEqual({
      totalBases: 0,
      aPct: 0,
      cPct: 0,
      gPct: 0,
      tPct: 0,
      nPct: 0,
      gcPct: 0,
      atPct: 0,
      topKmers: [],
    });

    const comp = sequenceComposition('atg atg ccn');
    // Normalized: ATGATGCCN (9 bases: 2A, 2C, 2G, 2T, 1N)
    // Canonical 3-mers: ATG(2), TGA(1), GAT(1), TGC(1), GCC(1) -> total 6
    expect(comp.totalBases).toBe(9);
    expect(comp.aPct).toBeCloseTo((2 / 9) * 100);
    expect(comp.cPct).toBeCloseTo((2 / 9) * 100);
    expect(comp.gPct).toBeCloseTo((2 / 9) * 100);
    expect(comp.tPct).toBeCloseTo((2 / 9) * 100);
    expect(comp.nPct).toBeCloseTo((1 / 9) * 100);
    expect(comp.gcPct).toBeCloseTo((4 / 9) * 100);
    expect(comp.atPct).toBeCloseTo((4 / 9) * 100);
    expect(comp.topKmers).toHaveLength(5);
    expect(comp.topKmers[0]).toEqual({ kmer: 'ATG', count: 2, pct: (2 / 6) * 100 });
    expect(comp.topKmers.slice(1).map((k) => k.kmer)).toEqual(['GAT', 'GCC', 'TGA', 'TGC']);
  });

  it('slices sequences for classification with clamping', () => {
    const seq = 'ABCDEFGHIJ';
    expect(sliceForClassification(seq, 1, 20)).toEqual({ sequence: seq, start: 1, end: 10 });
    expect(sliceForClassification(seq, -5, 4)).toEqual({ sequence: 'ABCD', start: 1, end: 4 });
    expect(sliceForClassification(seq, 4, 4)).toEqual({ sequence: 'DEFG', start: 4, end: 7 });
    expect(sliceForClassification(seq, 99, 4)).toEqual({ sequence: 'GHIJ', start: 7, end: 10 });
  });

  it('slices 100,000+ bp sequences for mutation while preserving exact reading frame', () => {
    const short = 'ATGCGATCG';
    expect(sliceForMutation(short, 4, 2, 100)).toEqual({
      sequence: short,
      position: 4,
      cdsStart: 2,
      offset: 0,
      codonOffset: 0,
      start: 1,
      end: 9,
    });

    // Build a 120,000 bp sequence with repeating distinct codons: ATG CGT AAC ...
    const codonBlock = 'ATGCGTAACGGTTCC'; // 15 bp = 5 codons
    const longSeq = codonBlock.repeat(8000); // 120,000 bp
    expect(longSeq.length).toBe(120000);

    for (const cdsStart of [1, 2, 3]) {
      for (const position of [250, 54322, 119995]) {
        const sliced = sliceForMutation(longSeq, position, cdsStart, 5000);
        expect(sliced.sequence.length).toBeLessThanOrEqual(5000);
        expect(sliced.start).toBeGreaterThanOrEqual(1);
        expect(sliced.end).toBeLessThanOrEqual(longSeq.length);
        expect(sliced.offset).toBe(sliced.start - 1);
        expect(sliced.position).toBe(position - sliced.offset);
        expect(sliced.position).toBeGreaterThanOrEqual(1);
        expect(sliced.position).toBeLessThanOrEqual(sliced.sequence.length);

        if (cdsStart <= sliced.offset) {
          expect((((sliced.start - cdsStart) % 3) + 3) % 3).toBe(0);
          expect(sliced.cdsStart).toBe(1);
        } else {
          expect(sliced.cdsStart).toBe(cdsStart - sliced.offset);
        }

        // Verify the reading frame modulo 3 and exact surrounding base match
        const origFrame = (((position - cdsStart) % 3) + 3) % 3;
        const slicedFrame = (((sliced.position - sliced.cdsStart) % 3) + 3) % 3;
        expect(slicedFrame).toBe(origFrame);
        expect(sliced.sequence[sliced.position - 1]).toBe(longSeq[position - 1]);
      }
    }
  });

  it('chunks sequences for AMR with overlap and handles small maxLen safely', () => {
    expect(chunkForAmr('')).toEqual([]);
    expect(chunkForAmr('ATGC', 100, 20)).toEqual([
      { sequence: 'ATGC', offset: 0, start: 1, end: 4 },
    ]);

    const seq = 'ACGT'.repeat(11250); // 45,000 bp
    const chunks = chunkForAmr(seq, 20000, 2000);
    expect(chunks.length).toBe(3);
    expect(chunks[0]).toMatchObject({ offset: 0, start: 1, end: 20000 });
    expect(chunks[1]).toMatchObject({ offset: 18000, start: 18001, end: 38000 });
    expect(chunks[2]).toMatchObject({ offset: 36000, start: 36001, end: 45000 });
    expect(chunks[0].sequence.slice(-2000)).toBe(chunks[1].sequence.slice(0, 2000));

    // When default overlap (2000) >= small maxLen (500), it must not loop infinitely
    const smallChunks = chunkForAmr('A'.repeat(1200), 500);
    expect(smallChunks.length).toBeGreaterThan(1);
    expect(smallChunks[0].start).toBe(1);
    expect(smallChunks[smallChunks.length - 1].end).toBe(1200);
  });

  it('chunks large VCF text by record count and JSON-encoded UTF-8 body bytes', () => {
    expect(chunkVcfText('#CHROM\tPOS\tID\n')).toEqual([]);

    const headers = '##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO';
    const rows = [
      'chr1\t10\télément1\tA\tG\t99\tPASS\t.',
      'chr1\t20\télément2\tC\tT\t99\tPASS\t.',
      'chr1\t30\télément3\tG\tA\t99\tPASS\t.',
      'chr1\t40\télément4\tT\tC\t99\tPASS\t.',
      'chr1\t50\télément5\tA\tC\t99\tPASS\t.',
    ];
    const fullVcf = `${headers}\n${rows.join('\n')}\n`;

    // Record limit batching (max 2 records per batch)
    const byRecord = chunkVcfText(fullVcf, { ...defaultLimits, vcf_records: 2 });
    expect(byRecord).toHaveLength(3);
    expect(byRecord.map(vcfRecordCount)).toEqual([2, 2, 1]);
    for (const batch of byRecord) {
      expect(batch.startsWith(headers)).toBe(true);
    }

    // Exact byte limit batching with UTF-8 + JSON escaping
    const twoRowBatch = `${headers}\n${rows[0]}\n${rows[1]}`;
    const exactBytes = new TextEncoder().encode(JSON.stringify({ vcf_text: twoRowBatch })).length;
    const byBytes = chunkVcfText(fullVcf, { ...defaultLimits, body_bytes: exactBytes });
    expect(byBytes.length).toBeGreaterThanOrEqual(3);
    for (const batch of byBytes) {
      const encodedLen = new TextEncoder().encode(JSON.stringify({ vcf_text: batch })).length;
      expect(encodedLen).toBeLessThanOrEqual(exactBytes);
      expect(batch.startsWith(headers)).toBe(true);
    }
    expect(byBytes.reduce((sum, batch) => sum + vcfRecordCount(batch), 0)).toBe(rows.length);
  });
});

describe('large-input helpers, merging, and O(1) fingerprinting', () => {
  it('shifts mutation position, window bounds, and HGVS codon numbers for >5000 bp coding inputs', () => {
    const seq = 'ATG'.repeat(1500) + 'ATGGTGCACCTGACTCCTGAGGAG' + 'CTG'.repeat(500);
    const fullPos = 4500 + 20; // GAG -> GTG at codon 1507 (4519 // 3 + 1 = 1507)
    const slice = sliceForMutation(seq, fullPos, 1, 5000);
    expect(slice.offset).toBeGreaterThan(0);
    expect(slice.codonOffset).toBe(Math.floor((slice.start - 1) / 3));

    const localCodonNum = Math.floor((slice.position - 1) / 3) + 1;
    const mockResponse: Schema['MutationResponse'] = {
      position: slice.position,
      reference_base: 'A',
      alternate_base: 'T',
      pathogenicity_score: 0.45,
      comparison_score: 0.45,
      score_method: 'coding_comparison_v1',
      raw_model_score: 0.3,
      verdict: 'Exploratory sequence comparison',
      is_harmful: null,
      delta_gc: 0,
      original_gc: 50,
      mutated_gc: 50,
      kmer_perturbation: 0.001,
      flanking_window_wt: 'TGACTCCTGAGGAGAAGTCTG',
      flanking_window_mut: 'TGACTCCTGGTGAGAAGTCTG',
      interpretation: `Sequence comparison at base ${slice.position}. Score 0.450. Variant at codon ${localCodonNum}.`,
      foundation_delta: null,
      codon_info: {
        variant_type: 'Missense',
        codon_ref: 'GAG',
        codon_mut: 'GTG',
        codon_number: localCodonNum,
        hgvs_protein: `p.Glu${localCodonNum}Val`,
        description: `Missense variant at codon ${localCodonNum}.`,
      },
      scored_window_start: 1,
      scored_window_end: 300,
      warnings: [],
      model_version: '3.1.0',
      provenance: 'fixture',
    };

    const adjusted = applyMutationSliceOffset(mockResponse, slice, seq.length);
    expect(adjusted.position).toBe(fullPos);
    expect(adjusted.scored_window_start).toBe(1 + slice.offset);
    expect(adjusted.scored_window_end).toBe(300 + slice.offset);
    expect(adjusted.codon_info?.codon_number).toBe(1507);
    expect(adjusted.codon_info?.hgvs_protein).toBe('p.Glu1507Val');
    expect(adjusted.codon_info?.description).toContain('at codon 1507');
    expect(adjusted.interpretation).toContain(`at base ${fullPos}`);
    expect(adjusted.interpretation).toContain('at codon 1507');
  });

  it('tracks original 1-based VCF file line numbers across merged batches', () => {
    const vcf = [
      '##fileformat=VCFv4.2',
      '#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO',
      '1\t10\tv1\tA\tG\t.\tPASS\t.',
      '',
      '1\t20\tv2\tC\tT\t.\tPASS\t.',
      '1\t30\tv3\tG\tA\t.\tPASS\t.',
    ].join('\n');

    const batches = chunkVcfRecords(vcf, { ...defaultLimits, vcf_records: 2 });
    expect(batches.map((b) => b.lineNumbers)).toEqual([[3, 5], [6]]);

    const makeRes = (ids: string[]): Schema['VcfBatchResponse'] => ({
      total_variants: ids.length,
      pathogenic_count: 0,
      benign_count: 0,
      vus_count: 0,
      header_lines: ['#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO'],
      scored_count: 0,
      unsupported_count: ids.length,
      invalid_count: 0,
      model_version: '3.1.0',
      provenance: 'fixture',
      warnings: ['Base warning'],
      variants: ids.map((id, idx) => ({
        status: 'unsupported',
        reason: 'Unmapped',
        line_number: idx + 2,
        variant_id: id,
        chromosome: '1',
        position: (idx + 1) * 10,
        ref_allele: 'A',
        alt_allele: 'G',
        raw_line: '',
        info_text: '.',
        samples: [],
      })),
    });

    const merged = mergeVcfBatches(
      [makeRes(['v1', 'v2']), makeRes(['v3'])],
      batches.map((b) => b.lineNumbers),
    );
    expect(merged.total_variants).toBe(3);
    expect(merged.unsupported_count).toBe(3);
    expect(merged.variants.map((v) => v.line_number)).toEqual([3, 5, 6]);
    expect(merged.warnings?.some((w) => w.includes('2 batches'))).toBe(true);
  });

  it('merges overlapping AMR chunks with offset coordinates, deduplication, and scaled query coverage', () => {
    const hitA: Schema['AmrHit'] = {
      gene_id: 'blaTEM1',
      gene_symbol: 'blaTEM-1',
      drug_class: 'Beta-Lactam',
      mechanism: 'Hydrolysis',
      identity_pct: 99.0,
      match_start: 18500,
      match_end: 19300,
      strand: '+',
      organism: 'E. coli',
      aligned_length: 800,
      reference_coverage_pct: 95,
      query_coverage_pct: 4.0,
      match_type: 'gene',
    };
    const hitB: Schema['AmrHit'] = {
      ...hitA,
      identity_pct: 99.8,
      match_start: 500,
      match_end: 1300,
    };
    const makeAmr = (hits: Schema['AmrHit'][]): Schema['AmrResponse'] => ({
      total_hits: hits.length,
      hits,
      fragments: [],
      targeted_drug_classes: hits.map((h) => h.drug_class),
      top_identity_pct: hits[0]?.identity_pct ?? 0,
      interpretation: 'fixture',
      coordinate_system: '1-based inclusive, original input sequence',
      model_version: '3.1.0',
      provenance: 'fixture',
      warnings: [],
    });

    const merged = mergeAmrChunks(
      [
        { res: makeAmr([hitA]), offset: 0, length: 20000 },
        { res: makeAmr([hitB]), offset: 18000, length: 20000 },
      ],
      38000,
    );
    expect(merged.total_hits).toBe(1);
    expect(merged.hits[0].match_start).toBe(18500);
    expect(merged.hits[0].match_end).toBe(19300);
    expect(merged.hits[0].identity_pct).toBe(99.8);
    expect(merged.hits[0].query_coverage_pct).toBeCloseTo((4.0 * 20000) / 38000, 1);
  });

  it('produces O(1) draft fingerprints sensitive to edits anywhere in the sequence', () => {
    const base = { ...emptyDraft(), sequence: 'ACGT'.repeat(5000) };
    const fp1 = draftFingerprint(base);
    expect(draftFingerprint({ ...base })).toBe(fp1);

    const middleEdited = base.sequence.slice(0, 10000) + 'T' + base.sequence.slice(10001);
    expect(draftFingerprint({ ...base, sequence: middleEdited })).not.toBe(fp1);
    expect(draftFingerprint({ ...base, windowStart: 120 })).not.toBe(fp1);
  });
});

describe('safe genome upload validation', () => {
  it('rejects unsupported outer file extensions', async () => {
    for (const filename of ['photo.png', 'document.pdf', 'archive.rar', 'script.py']) {
      const file = new File(['>seq\nACGTACGT\n'], filename, { type: 'application/octet-stream' });
      await expect(readUploadedFile(file)).rejects.toThrow(/Safe upload blocked/i);
    }
  });

  it('rejects binary files disguised with a .fasta extension or wrapped in .zip/.gz', async () => {
    const pngBytes = new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0x00]);
    const exeBytes = new Uint8Array([0x4d, 0x5a, 0x90, 0x00, 0x03, 0x00, 0x00, 0x00]);

    await expect(readUploadedFile(new File([pngBytes], 'fake.fasta'))).rejects.toThrow(
      /Binary or non-genomic/i,
    );
    await expect(readUploadedFile(new File([exeBytes], 'fake.txt'))).rejects.toThrow(
      /Binary or non-genomic/i,
    );

    const gzFake = await compressBytes(pngBytes, 'gzip');
    await expect(readUploadedFile(new File([gzFake], 'spoof.fasta.gz'))).rejects.toThrow(
      /Binary or non-genomic/i,
    );

    const zipFake = buildTestZip([
      { name: 'spoof.fasta', uncompressed: pngBytes, compressed: pngBytes, method: 0 },
    ]);
    await expect(readUploadedFile(new File([zipFake], 'spoof.zip'))).rejects.toThrow(
      /Binary or non-genomic/i,
    );
  });

  it('rejects .zip archives containing only non-genomic files', async () => {
    const encoder = new TextEncoder();
    const htmlBytes = encoder.encode('<html><body>hello</body></html>');
    const exeBytes = encoder.encode('not an exe body');
    const pdfBytes = encoder.encode('%PDF-1.7\n');

    const badZip = buildTestZip([
      { name: 'malware.exe', uncompressed: exeBytes, compressed: exeBytes, method: 0 },
      { name: 'notes.pdf', uncompressed: pdfBytes, compressed: pdfBytes, method: 0 },
      { name: 'index.html', uncompressed: htmlBytes, compressed: htmlBytes, method: 0 },
    ]);
    await expect(readUploadedFile(new File([badZip], 'non-genome.zip'))).rejects.toThrow(
      /does not contain a supported genome sequence file/i,
    );
  });

  it('rejects .txt, .fasta, or .zip entries containing arbitrary non-genomic text or code', async () => {
    const encoder = new TextEncoder();
    const payloads = [
      '{"hello": "world", "count": 42}',
      'console.log("hello world"); const x = 1;',
      'This is an ordinary English paragraph describing software behavior without DNA bases.',
    ];
    for (const content of payloads) {
      await expect(readUploadedFile(new File([content], 'random.txt'))).rejects.toThrow(
        /not a valid genome sequence/i,
      );
      const bytes = encoder.encode(content);
      const textZip = buildTestZip([
        { name: 'random.txt', uncompressed: bytes, compressed: bytes, method: 0 },
      ]);
      await expect(readUploadedFile(new File([textZip], 'random.zip'))).rejects.toThrow(
        /not a valid genome sequence/i,
      );
    }

    await expect(
      readUploadedFile(new File(['>bad\n<script>alert(1)</script>\n'], 'xss.fasta')),
    ).rejects.toThrow(/not a valid genome sequence/i);
    expect(() => validateGenomePayloadText('   \n  ')).toThrow(/empty/i);
  });

  it('rejects .gz/.bgz archives wrapping non-genomic filenames', async () => {
    const gzExe = await compressBytes('>seq\nACGTACGT\n', 'gzip');
    await expect(readUploadedFile(new File([gzExe], 'payload.exe.gz'))).rejects.toThrow(
      /Compressed archive must wrap a supported genome file/i,
    );
    await expect(readUploadedFile(new File([gzExe], 'archive.bgz'))).rejects.toThrow(
      /Compressed archive must wrap a supported genome file/i,
    );
  });

  it('accepts valid .fasta, .fastq, .gbk, .vcf, .gz, and .zip genome archives', async () => {
    const encoder = new TextEncoder();
    const fasta = '>chr1\nACGTACGTACGT\n';
    const fastq = '@r1\nACGTACGT\n+\nIIIIIIII\n';
    const genbank = 'LOCUS       TEST 8 bp DNA\nORIGIN\n        1 atgcatgc\n//\n';
    const vcf = '#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n1\t10\trs1\tA\tG\t99\tPASS\t.\n';

    await expect(readUploadedFile(new File([fasta], 'seq.fasta'))).resolves.toMatchObject({
      name: 'seq.fasta',
    });
    await expect(readUploadedFile(new File([fastq], 'reads.fastq'))).resolves.toMatchObject({
      name: 'reads.fastq',
    });
    await expect(readUploadedFile(new File([genbank], 'locus.gbk'))).resolves.toMatchObject({
      name: 'locus.gbk',
    });
    await expect(readUploadedFile(new File([vcf], 'calls.vcf'))).resolves.toMatchObject({
      name: 'calls.vcf',
    });

    const gzFasta = await compressBytes(fasta, 'gzip');
    await expect(readUploadedFile(new File([gzFasta], 'genome.fasta.gz'))).resolves.toEqual({
      text: fasta,
      name: 'genome.fasta',
    });

    // Ensures strict genome extension wins over an accompanying README.txt in the same ZIP
    const readmeBytes = encoder.encode('Ordinary readme prose about this genome dataset.');
    const fastaBytes = encoder.encode(fasta);
    const deflatedFasta = await compressBytes(fastaBytes, 'deflate-raw');
    const mixedZip = buildTestZip([
      { name: 'README.txt', uncompressed: readmeBytes, compressed: readmeBytes, method: 0 },
      { name: 'genome.fasta', uncompressed: fastaBytes, compressed: deflatedFasta, method: 8 },
    ]);
    await expect(readUploadedFile(new File([mixedZip], 'bundle.zip'))).resolves.toEqual({
      text: fasta,
      name: 'genome.fasta',
    });
  });
});
